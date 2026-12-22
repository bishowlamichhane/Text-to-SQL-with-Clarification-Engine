"""Build the public replay page and the README chart from two saved eval runs. No model, no database:

uv run python -m t2s.demo.build evals/results/<baseline>.json evals/results/<engine>.json
"""

import argparse
import datetime as dt
import json
import statistics
from importlib.resources import files
from pathlib import Path
from typing import Any

from t2s.demo.sql_view import segments

PAGE = Path("docs/index.html")
CHART = Path("docs/results.svg")
QUIET = "-clr-053-readings.json"  # evidence for the "same answer, so it doesn't ask" example, next to the engine run
START, START_OPTION = "amb-023", 1  # the page opens on products sold, meaning different products
START_QUESTION = "How many products did we sell in 2017?"  # shortened; the replay shows the recorded wording
START_HOW = ["Counting every item sold", "Counting each product once"]  # its two meanings, in plain words
QUIET_HOW = ["Counting the delivery fee", "Counting only the items"]  # the same for the other example
START_MISTAKE = "amb-017"  # the replay opens on a miss: "last month", where the engine should have asked
UNITS = {  # how to show a number; the data itself has no units
    **dict.fromkeys(("amb-009", "amb-012", "amb-014", "amb-043", "amb-046", "clr-020", "clr-044"), "R$"),
    **dict.fromkeys(("amb-005", "clr-033"), "days"),
    "clr-034": "grams",
}


def _meaning_of_never(outcomes: list[dict[str, Any]]) -> int | None:
    return next((i for i, o in enumerate(outcomes) if o["correct"]), None)


def _asked_outcome(outcome: dict[str, Any]) -> str:
    """How the person gets the right number for this meaning: from the first reply, a button, typing it in, or not."""
    if not outcome["correct"]:
        return "no"
    if outcome["rule_pick"] is not None:
        return "button"
    return "typed" if outcome["typed_reply"] else "answer"


def _is_mistake(engine: dict[str, Any]) -> bool:
    asked_needlessly = engine["kind"] == "question" and engine["category"] != "ambiguous"
    answered_the_impossible = engine["category"] == "unanswerable" and engine["kind"] != "refusal"
    return asked_needlessly or answered_the_impossible or any(not o["correct"] for o in engine["outcomes"])


def _item(never: dict[str, Any], asks: dict[str, Any]) -> dict[str, Any]:
    meaning_of_option = {o["rule_pick"]: i for i, o in enumerate(asks["outcomes"]) if o["rule_pick"] is not None}
    never_means = _meaning_of_never(never["outcomes"])
    option_sql = [o["sql"] for o in asks["options"]]
    return {
        "id": never["id"],
        "question": never["question"],
        "category": never["category"],
        "unit": UNITS.get(never["id"]),
        "meanings": [
            {"meant": n["meant"], "right": n["gold"], "never": n["correct"], "asks": _asked_outcome(a)}
            for n, a in zip(never["outcomes"], asks["outcomes"], strict=True)
        ],
        "never": {
            "kind": never["kind"],
            "text": never["text"],
            "result": never["result"],
            "meaning": never_means,
            "sql": segments(
                never["sql"],
                [s for i, s in enumerate(option_sql) if meaning_of_option.get(i) not in (None, never_means)],
            ),
            "seconds": never["seconds"],
        },
        "asks": {
            "kind": asks["kind"],
            "text": asks["text"],
            "result": asks["result"],
            "meaning": _meaning_of_never(asks["outcomes"]) if asks["kind"] == "answer" else None,
            "sql": segments(asks["sql"], []),
            "options": [
                {
                    "label": o["label"],
                    "result": o["result"],
                    "meaning": meaning_of_option.get(i),
                    "sql": segments(o["sql"], option_sql[:i] + option_sql[i + 1 :]),
                }
                for i, o in enumerate(asks["options"])
            ],
            "seconds": asks["seconds"],
        },
        "mistake": _is_mistake(asks),
    }


def _without_cost(summary: dict[str, Any]) -> dict[str, Any]:
    """The page shows what asking costs as a ratio. The amounts stay in the result files."""
    return {k: v for k, v in summary.items() if k != "cost_usd"}


def page_data(baseline: dict[str, Any], engine: dict[str, Any], quiet: dict[str, Any]) -> dict[str, Any]:
    if (baseline["system"], engine["system"]) != ("baseline", "engine"):
        raise ValueError("give the baseline run first, then the engine run")
    if baseline["dataset"] != engine["dataset"]:
        raise ValueError("the two runs used different questions")
    if quiet["run_id"] != engine["run_id"]:
        raise ValueError("the 'same answer' example comes from another run")
    items = [_item(n, a) for n, a in zip(baseline["items"], engine["items"], strict=True)]
    day = dt.datetime.fromisoformat(engine["date"])
    return {
        "start": {
            "item": START,
            "question": START_QUESTION,
            "option": START_OPTION,
            "how": START_HOW,
            "mistake": START_MISTAKE,
        },
        "date": f"{day.day} {day:%B %Y}",
        "runs": [baseline["run_id"], engine["run_id"]],
        "ceiling": statistics.mean(1 / len(i["meanings"]) for i in items if i["category"] == "ambiguous"),
        "summary": {"never": _without_cost(baseline["summary"]), "asks": _without_cost(engine["summary"])},
        "cost_ratio": engine["summary"]["cost_usd"]["per_question"] / baseline["summary"]["cost_usd"]["per_question"],
        "quiet": {
            "question": quiet["question"],
            "readings": [
                {"how": how, "result": r["result"]} for how, r in zip(QUIET_HOW, quiet["readings"], strict=True)
            ],
        },
        "items": items,
    }


def load(baseline: Path, engine: Path) -> dict[str, Any]:
    paths = (baseline, engine, engine.with_name(engine.stem + QUIET))
    return page_data(*(json.loads(p.read_text(encoding="utf-8")) for p in paths))


def in_map_order(data: dict[str, Any]) -> list[dict[str, Any]]:
    """The ambiguous questions, the ones the engine gets fully right first. The page sorts them the same way."""
    ambiguous = [i for i in data["items"] if i["category"] == "ambiguous"]
    return sorted(ambiguous, key=lambda i: (sum(m["asks"] == "no" for m in i["meanings"]), len(i["meanings"]), i["id"]))


def chart_svg(data: dict[str, Any]) -> str:
    """The README chart: the same map of squares as the page. One column per question, one square per meaning."""
    ink, right, wrong = "#1b1e22", "#1d7a4c", "#ffbdab"  # the same colours as the page
    left, step, size, gap = 196, 28, 23, 4
    parts = []
    rows = [("Without asking", "never", 28), ("Asking first", "asks", 142)]
    for name, key, top in rows:
        score = data["summary"][key]["accuracy"]["ambiguous_any_reading"]["value"]
        parts.append(f'<text x="28" y="{top + 18}" class="n">{name}</text>')
        parts.append(f'<text x="26" y="{top + 62}" class="v">{score:.1%}</text>')
        for col, item in enumerate(in_map_order(data)):
            for row, meaning in enumerate(item["meanings"]):
                colour = right if meaning[key] not in (False, "no") else wrong
                x, y = left + col * step, top + row * (size + gap)
                parts.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="{colour}"/>')
    width, height, y = left + 24 * step - (step - size) + 28, 290, 262
    parts.append(f'<rect x="{left}" y="{y - 12}" width="14" height="14" fill="{right}"/>')
    parts.append(f'<text x="{left + 22}" y="{y}" class="l">You get the number you meant</text>')
    parts.append(f'<rect x="{left + 244}" y="{y - 12}" width="14" height="14" fill="{wrong}"/>')
    parts.append(f'<text x="{left + 266}" y="{y}" class="l">You get a different one</text>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="24 ambiguous questions, one column each, one square for each thing the person could have meant. '
        'Far more squares are green when the engine asks first.">'
        f"<style>text{{font-family:system-ui,'Segoe UI',Helvetica,Arial,sans-serif;fill:{ink}}}"
        ".n{font-size:16px;font-weight:600}.v{font-size:40px;font-weight:700;letter-spacing:-1px}.l{font-size:14px}</style>"
        f'<rect width="{width}" height="{height}" fill="#fff"/>' + "".join(parts) + "</svg>\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("engine", type=Path)
    args = parser.parse_args()
    data = load(args.baseline, args.engine)
    template = files("t2s.demo").joinpath("template.html").read_text(encoding="utf-8")
    # "<" is escaped so that no text in the data can close the script tag.
    page = template.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
    PAGE.write_text(page, encoding="utf-8", newline="\n")
    CHART.write_text(chart_svg(data), encoding="utf-8", newline="\n")
    print(f"Wrote {PAGE.as_posix()} ({len(page) // 1024} KB) and {CHART.as_posix()}")


if __name__ == "__main__":
    main()
