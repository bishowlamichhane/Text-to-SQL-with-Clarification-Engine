"""Run a system over the eval set and save the result:

    uv run python -m t2s.evals.run --system baseline --split dev
    uv run python -m t2s.evals.run --system engine   --split dev

Systems: `baseline` and `engine` are the real ones. `oracle` (always right) and `null` (always wrong) are free and
check the scorer itself; they save nothing. Identical model calls come from the disk cache, so a re-run costs nothing.
`--limit N` runs a few items to look at cost and prints the outcome, but saves no result file.
"""

import argparse
import datetime as dt
import json
import subprocess
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import anthropic

from t2s import pipeline, prompts
from t2s.compare import answers_match
from t2s.config import Settings
from t2s.db.execute import DatabaseUnavailableError, QueryResult, run_select
from t2s.evals import simulated_user
from t2s.evals.items import Item, dataset_version, load_items
from t2s.evals.score import print_summary, summarise
from t2s.llm import LLM, SMALL_MODEL, SQL_MODEL, BudgetExceededError, ModelOutputError, Usage
from t2s.pipeline import Option, Turn

RESULTS = Path("evals/results")
WORKERS = 4
ROWS_SAVED = 12

Gold = dict[str, list[QueryResult]]  # reading id -> every accepted result for it


class BrokenGoldError(RuntimeError):
    """A gold query failed, so nothing can be scored against it."""


@dataclass(frozen=True)
class System:
    first_turn: Callable[[Item, Gold], Turn]
    reply: Callable[[Item, Turn, str], Turn]


def build_system(name: str, llm: LLM, settings: Settings) -> System:
    def no_reply(item: Item, turn: Turn, text: str) -> Turn:
        return Turn("error", "this system takes no replies")

    if name == "baseline":
        return System(lambda item, gold: pipeline.answer_directly(llm, settings, item.question), no_reply)
    if name == "engine":
        return System(
            lambda item, gold: pipeline.ask_or_answer(llm, settings, item.question),
            lambda item, turn, text: pipeline.answer_reply(llm, settings, item.question, turn, text),
        )
    if name == "null":
        wrong = QueryResult(["x"], [("not an answer",)])
        return System(lambda item, gold: Turn("answer", "always wrong", sql="", result=wrong), no_reply)

    def oracle(item: Item, gold: Gold) -> Turn:
        if item.category == "unanswerable":
            return Turn("refusal", "not in the data")
        options = [Option(r.description, r.gold_sql, gold[r.id][0]) for r in item.interpretations]
        if len(options) == 1:
            return Turn("answer", options[0].label, sql=options[0].sql, result=options[0].result)
        return Turn("question", "Which one?", options=options)

    return System(oracle, no_reply)


def is_correct(turn: Turn, accepted: list[QueryResult]) -> bool:
    return (
        turn.kind == "answer" and turn.result is not None and any(answers_match(turn.result, gold) for gold in accepted)
    )


def _rows(result: QueryResult | None) -> dict[str, Any] | None:
    if result is None:
        return None
    shown = [[v if isinstance(v, (int, float, str, type(None))) else str(v) for v in r] for r in result.rows]
    return {
        "columns": result.columns,
        "rows": shown[:ROWS_SAVED],
        "row_count": len(shown),
        "error": result.error,
    }


def _outcome(llm: LLM, system: System, item: Item, turn: Turn, meant: str, accepted: list[QueryResult], user: str):
    """What happens when the user meant this reading. Returns (outcome, engine usages, user usages)."""
    base = {"rule_pick": None, "user_pick": None, "user_agrees_with_rule": None, "typed_reply": False}
    if turn.kind != "question":
        return {**base, "correct": is_correct(turn, accepted), "final": None}, [], []

    rule_pick = simulated_user.by_result(turn, accepted)
    user_usages: list[Usage] = []
    pick, agrees = rule_pick, None
    if user == "model":
        try:
            pick, usage = simulated_user.ask_model(llm, item.question, meant, turn)
        except ModelOutputError as err:
            pick, usage = None, err.usage
        user_usages.append(usage)
        agrees = pick == rule_pick
    usages: list[Usage] = []
    if pick is None:
        final = system.reply(item, turn, f"None of these. I meant: {meant}")
        usages = final.usages
    else:
        final = pipeline.choose(turn, pick)
    outcome = {
        "rule_pick": rule_pick,
        "user_pick": pick,
        "user_agrees_with_rule": agrees,
        "typed_reply": pick is None,
        "correct": is_correct(final, accepted),
        "final": {"kind": final.kind, "text": final.text, "sql": final.sql, "result": _rows(final.result)},
    }
    return outcome, usages, user_usages


def run_item(llm: LLM, settings: Settings, system: System, item: Item, user: str) -> dict[str, Any]:
    gold = {r.id: [run_select(settings, q) for q in [r.gold_sql, *r.also_accept]] for r in item.interpretations}
    broken = [g.error for results in gold.values() for g in results if not g.ok]
    if broken:
        raise BrokenGoldError(broken[0])
    turn = system.first_turn(item, gold)
    outcomes, reply_usages, user_usages = [], [], []
    for reading in item.interpretations:
        meant = reading.description if item.category == "ambiguous" else item.question
        outcome, used, user_used = _outcome(llm, system, item, turn, meant, gold[reading.id], user)
        outcomes.append({"reading": reading.id, "meant": meant, "gold": _rows(gold[reading.id][0]), **outcome})
        reply_usages += used
        user_usages += user_used

    # The first turn happens once; a typed reply happens only for some readings, so it is averaged over them.
    share = 1 / max(1, len(item.interpretations))
    first, later = turn.usages, reply_usages

    def tokens(field: str) -> float:
        return sum(getattr(u, field) for u in first) + share * sum(getattr(u, field) for u in later)

    return {
        "id": item.id,
        "question": item.question,
        "category": item.category,
        "ambiguity_type": item.ambiguity_type,
        "intended": item.intended,
        "kind": turn.kind,
        "text": turn.text,
        "sql": turn.sql,
        "result": _rows(turn.result),
        "options": [{"label": o.label, "sql": o.sql, "result": _rows(o.result)} for o in turn.options],
        "readings_considered": turn.readings_considered,
        "outcomes": outcomes,
        "turns": 1 + (turn.kind == "question"),
        "seconds": round(sum(u.seconds for u in first) + turn.db_ms / 1000, 3),
        "db_ms": round(turn.db_ms, 1),
        "cost_usd": sum(u.cost_usd for u in first) + share * sum(u.cost_usd for u in later),
        "user_cost_usd": sum(u.cost_usd for u in user_usages),
        "tokens": {
            "input": tokens("input_tokens"),
            "output": tokens("output_tokens"),
            "cache_read": tokens("cache_read_tokens"),
            "cache_write": tokens("cache_write_tokens"),
        },
    }


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--system", choices=["baseline", "engine", "oracle", "null"], required=True)
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--user", choices=["model", "rule"], default="model", help="who answers the questions")
    parser.add_argument("--limit", type=int, help="run only every k-th item, N in total; nothing is saved")
    args = parser.parse_args()

    settings = Settings()  # type: ignore[call-arg]
    llm = LLM(settings)
    items = load_items(args.split)
    if args.limit:
        items = items[:: max(1, len(items) // args.limit)][: args.limit]
    system = build_system(args.system, llm, settings)
    user = "rule" if args.system in ("oracle", "null") else args.user

    def work(item: Item) -> dict[str, Any] | str:
        try:
            return run_item(llm, settings, system, item, user)
        except (anthropic.APIError, BudgetExceededError, DatabaseUnavailableError, BrokenGoldError) as err:
            return f"{item.id}: {type(err).__name__}: {err}"

    # The first item runs alone so that it fills the prompt cache for the others.
    results = [work(items[0])]
    with ThreadPoolExecutor(WORKERS) as pool:
        results += pool.map(work, items[1:])
    spent = llm.run_usd
    failures = [r for r in results if isinstance(r, str)]
    if failures:
        print("\n".join(failures))
        print(f"{len(failures)} item(s) could not be scored (API, budget or database problem). Nothing was saved.")
        print(f"Spent ${spent:.4f}. Run the same command again: finished calls are cached and free.")
        return 1

    records = [r for r in results if isinstance(r, dict)]
    summary = summarise(records)
    print_summary(summary)
    print(f"\nSpent ${spent:.4f} on this run, ${llm.spent_usd:.4f} of ${settings.t2s_budget_usd:.2f} in total.")
    if args.limit or args.system in ("oracle", "null"):
        for r in records if args.limit else []:
            print(f"  {r['id']} {r['kind']:<9} ${r['cost_usd']:.4f} {r['seconds']:>6.1f}s  {r['question']}")
        return 0

    now = dt.datetime.now(dt.UTC)
    run_id = f"{now:%Y%m%dT%H%M%S}-{args.system}-{args.split}"
    report = {
        "run_id": run_id,
        "command": "python -m t2s.evals.run " + " ".join(sys.argv[1:]),
        "date": now.isoformat(timespec="seconds"),
        "git_commit": _git("rev-parse", "HEAD"),
        "uncommitted_changes": bool(_git("status", "--porcelain", "--", "src", "evals/data")),
        "dataset": {"version": dataset_version(), "split": args.split, "items": len(records)},
        "system": args.system,
        "models": {"sql": SQL_MODEL, "simulated_user": SMALL_MODEL if user == "model" else "rule"},
        "effort": pipeline.EFFORT,
        "prompt_version": prompts.VERSION,
        "summary": summary,
        "items": records,
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"{run_id}.json"
    path.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Saved {path.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
