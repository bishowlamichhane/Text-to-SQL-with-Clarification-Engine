"""Read saved result files (free):

uv run python -m t2s.evals.report evals/results/A.json evals/results/B.json     the numbers side by side
uv run python -m t2s.evals.report evals/results/A.json --failures               every item that went wrong
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def show(value: Any) -> str:
    if isinstance(value, dict):
        return "-" if value["value"] is None else f"{value['value']:.1%} ({value['hits']:g}/{value['n']})"
    return "-" if value is None else str(value)


def side_by_side(reports: list[dict[str, Any]]) -> None:
    print(f"{'':<42}" + "".join(f"{r['system'] + ' ' + r['dataset']['split']:<22}" for r in reports))
    for section, first in reports[0]["summary"].items():
        for name in first if isinstance(first, dict) else [None]:
            cells = [r["summary"][section][name] if name else r["summary"][section] for r in reports]
            print(f"{section + ('.' + name if name else ''):<42}" + "".join(f"{show(c):<22}" for c in cells))


def _rows(result: dict[str, Any] | None) -> str:
    if result is None:
        return "nothing"
    return result["error"] or str(result["rows"][:4])[:180]


def failures(report: dict[str, Any]) -> None:
    shown = 0
    for item in report["items"]:
        wrong_kind = item["category"] == "unanswerable" and item["kind"] != "refusal"
        disagreed = any(o["user_agrees_with_rule"] is False for o in item["outcomes"])
        if not (wrong_kind or disagreed or any(not o["correct"] for o in item["outcomes"])):
            continue
        shown += 1
        print(f"\n[{item['id']}] {item['question']}\n  {item['kind']}: {item['text']}")
        if item["sql"]:
            print(f"  got {_rows(item['result'])}\n  sql {' '.join(item['sql'].split())[:400]}")
        for i, option in enumerate(item["options"]):
            print(f"  option {i}: {option['label']} = {_rows(option['result'])}")
        for o in item["outcomes"]:
            line = f"  {'ok   ' if o['correct'] else 'WRONG'} meant: {o['meant']} | gold {_rows(o['gold'])}"
            if item["kind"] == "question":
                line += f" | right option {o['rule_pick']}, user picked {o['user_pick']}"
            if o["typed_reply"]:
                line += f" | typed reply -> {_rows(o['final']['result'])}"
            print(line)
    print(f"\n{shown} of {len(report['items'])} items shown")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # the Windows console is cp1252
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--failures", action="store_true")
    args = parser.parse_args()
    reports = [json.loads(f.read_text(encoding="utf-8")) for f in args.files]
    if args.failures:
        for report in reports:
            print(f"===== {report['run_id']}")
            failures(report)
    else:
        side_by_side(reports)


if __name__ == "__main__":
    main()
