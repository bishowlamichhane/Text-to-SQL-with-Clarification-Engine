"""Turn per-item records into the numbers we report. Pure functions: no model, no database.

A record holds one item's first turn and one outcome per reading the user could have meant (see run.py).
Ambiguous items are scored in two ways:
- intended: the user means the conventional reading;
- any reading: the average over all the readings, so no one can say we picked the reading that suits us.
"""

import statistics
from typing import Any

Record = dict[str, Any]


def rate(hits: float, total: int) -> dict[str, Any]:
    return {"value": round(hits / total, 4) if total else None, "hits": round(hits, 2), "n": total}


def _intended(record: Record) -> dict[str, Any]:
    return next(o for o in record["outcomes"] if o["reading"] == record["intended"])


def _any_reading(record: Record) -> float:
    return statistics.mean(o["correct"] for o in record["outcomes"])


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[min(len(ordered) - 1, int(q * len(ordered)))], 2)


def summarise(records: list[Record]) -> dict[str, Any]:
    by = {c: [r for r in records if r["category"] == c] for c in ("ambiguous", "clear", "unanswerable")}
    amb, clear, una = by["ambiguous"], by["clear"], by["unanswerable"]
    asked = [r for r in records if r["kind"] == "question"]
    answered = [r for r in records if r["kind"] == "answer"]
    correct = (
        sum(_any_reading(r) for r in amb)
        + sum(_intended(r)["correct"] for r in clear)
        + sum(r["kind"] == "refusal" for r in una)
    )
    cost = sum(r["cost_usd"] for r in records)
    asked_outcomes = [o for r in asked if r["category"] != "unanswerable" for o in r["outcomes"]]
    judged = [o for o in asked_outcomes if o["user_agrees_with_rule"] is not None]
    seconds = [r["seconds"] for r in records]

    def wrong_without_asking(group: list[Record]) -> float:
        return sum(1 - _any_reading(r) for r in group if r["kind"] == "answer")

    return {
        "accuracy": {
            "ambiguous_any_reading": rate(sum(_any_reading(r) for r in amb), len(amb)),
            "ambiguous_intended": rate(sum(_intended(r)["correct"] for r in amb), len(amb)),
            "clear": rate(sum(_intended(r)["correct"] for r in clear), len(clear)),
            "unanswerable_declined": rate(sum(r["kind"] == "refusal" for r in una), len(una)),
        },
        "confidently_wrong": {
            "ambiguous_any_reading": rate(wrong_without_asking(amb), len(amb)),
            "ambiguous_intended": rate(
                sum(r["kind"] == "answer" and not _intended(r)["correct"] for r in amb), len(amb)
            ),
            "clear": rate(wrong_without_asking(clear), len(clear)),
            "unanswerable": rate(sum(r["kind"] == "answer" for r in una), len(una)),
        },
        "clarification": {
            "recall": rate(sum(r["kind"] == "question" for r in amb), len(amb)),
            "precision": rate(sum(r["category"] == "ambiguous" for r in asked), len(asked)),
            "unnecessary_on_clear": rate(sum(r["kind"] == "question" for r in clear), len(clear)),
            "right_option_offered": rate(sum(o["rule_pick"] is not None for o in asked_outcomes), len(asked_outcomes)),
            "user_agrees_with_rule": rate(sum(o["user_agrees_with_rule"] for o in judged), len(judged)),
        },
        "errors": {
            "failed_queries_or_replies": rate(sum(r["kind"] == "error" for r in records), len(records)),
            "refused_answerable": rate(sum(r["kind"] == "refusal" for r in amb + clear), len(amb) + len(clear)),
        },
        "turns_per_question": round(statistics.mean(r["turns"] for r in records), 2) if records else None,
        "first_response_seconds": {"p50": percentile(seconds, 0.5), "p95": percentile(seconds, 0.95)},
        "cost_usd": {
            "per_question": round(cost / len(records), 5) if records else None,
            "per_correct_answer": round(cost / correct, 5) if correct else None,
            "simulated_user_total": round(sum(r["user_cost_usd"] for r in records), 5),
        },
        "tokens_per_question": {
            k: round(statistics.mean(r["tokens"][k] for r in records)) if records else None
            for k in ("input", "output", "cache_read", "cache_write")
        },
        "answered_without_asking": len(answered),
    }


def print_summary(summary: dict[str, Any]) -> None:
    for section, values in summary.items():
        if not isinstance(values, dict):
            print(f"{section:<44}{values}")
            continue
        for name, value in values.items():
            if isinstance(value, dict):
                shown = "-" if value["value"] is None else f"{value['value']:.1%}  ({value['hits']:g}/{value['n']})"
            else:
                shown = str(value)
            print(f"{section + '.' + name:<44}{shown}")
