"""Check the eval set against the real database, for free (no model calls):

    uv run python -m t2s.evals.check_items

- every gold query passes the SQL guard, runs and returns something;
- every ambiguous item's readings give different answers (otherwise it isn't ambiguous in practice);
- the grader accepts gold itself and rejects an empty answer (known-good and known-bad).
"""

import sys
from itertools import combinations

from t2s.compare import answers_match
from t2s.config import Settings
from t2s.db.execute import QueryResult, run_select
from t2s.evals.items import Interpretation, Item, load_items


def accepted_results(settings: Settings, reading: Interpretation) -> list[QueryResult]:
    return [run_select(settings, sql) for sql in [reading.gold_sql, *reading.also_accept]]


def problems_with(settings: Settings, item: Item) -> list[str]:
    found = []
    results = {r.id: accepted_results(settings, r) for r in item.interpretations}
    for reading_id, accepted in results.items():
        for result in accepted:
            if not result.ok:
                found.append(f"{reading_id}: {result.error}")
            elif not result.rows or all(v is None for v in result.rows[0]):
                found.append(f"{reading_id}: empty result")
            elif result.truncated:
                found.append(f"{reading_id}: too many rows")
            elif not answers_match(result, result):
                found.append(f"{reading_id}: the grader rejects gold itself")
            elif answers_match(QueryResult(["x"], []), result):
                found.append(f"{reading_id}: the grader accepts an empty answer")
    for (a, left), (b, right) in combinations(results.items(), 2):
        if any(answers_match(x, y) or answers_match(y, x) for x in left for y in right):
            found.append(f"{a} and {b} give the same answer")

    expected = {"clear": "answer", "ambiguous": "clarify", "unanswerable": "refuse"}[item.category]
    if item.expected_behavior != expected:
        found.append(f"expected_behavior should be {expected}")
    if item.interpretations and item.intended not in results:
        found.append(f"intended reading {item.intended!r} doesn't exist")
    if item.category == "ambiguous" and len(item.interpretations) < 2:
        found.append("an ambiguous item needs at least 2 readings")
    return found


def main() -> int:
    settings = Settings()  # type: ignore[call-arg]
    items = load_items()
    bad = 0
    for duplicate in {i.question for i in items if [j.question for j in items].count(i.question) > 1}:
        print(f"duplicate question: {duplicate}")
        bad += 1
    for item in items:
        for problem in problems_with(settings, item):
            print(f"{item.id} [{item.question}] {problem}")
            bad += 1
    print(f"{len(items)} items checked, {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
