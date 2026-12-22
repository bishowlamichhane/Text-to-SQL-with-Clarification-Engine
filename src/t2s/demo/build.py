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

PAGE = Path("docs/index.html")
CHART = Path("docs/results.svg")
NEVER, ASKS = "#f47230", "#257de0"  # the same two colours as the page
START = "amb-009"  # the question the page opens on: revenue in November 2017, three right answers


def _run(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": item["kind"],
        "text": item["text"],
        "sql": item["sql"],
        "result": item["result"],
        "options": item["options"],
        "outcomes": [{"correct": o["correct"]} for o in item["outcomes"]],
        "seconds": item["seconds"],
        "cost": item["cost_usd"],
    }


def _is_mistake(engine: dict[str, Any]) -> bool:
    asked_needlessly = engine["kind"] == "question" and engine["category"] != "ambiguous"
    answered_the_impossible = engine["category"] == "unanswerable" and engine["kind"] != "refusal"
    return asked_needlessly or answered_the_impossible or any(not o["correct"] for o in engine["outcomes"])


def page_data(baseline: dict[str, Any], engine: dict[str, Any]) -> dict[str, Any]:
    if (baseline["system"], engine["system"]) != ("baseline", "engine"):
        raise ValueError("give the baseline run first, then the engine run")
    if baseline["dataset"] != engine["dataset"]:
        raise ValueError("the two runs used different questions")
    items = []
    for never, asks in zip(baseline["items"], engine["items"], strict=True):
        items.append(
            {
                "id": never["id"],
                "question": never["question"],
                "category": never["category"],
                "readings": [{"meant": o["meant"], "gold": o["gold"]} for o in never["outcomes"]],
                "never": _run(never),
                "asks": _run(asks),
                "mistake": _is_mistake(asks),
            }
        )
    day = dt.datetime.fromisoformat(engine["date"])
    return {
        "start": START if any(i["id"] == START for i in items) else items[0]["id"],
        "date": f"{day.day} {day:%B %Y}",
        "ceiling": statistics.mean(1 / len(i["readings"]) for i in items if i["category"] == "ambiguous"),
        "summary": {"never": baseline["summary"], "asks": engine["summary"]},
        "items": items,
    }


def chart_svg(data: dict[str, Any]) -> str:
    """The headline chart for the README. Same colours as the page."""
    never, asks = (data["summary"][k]["accuracy"] for k in ("never", "asks"))
    groups = [
        ("Ambiguous questions, averaged over every meaning", "ambiguous_any_reading"),
        ("Ambiguous questions, the person means the most common one", "ambiguous_intended"),
        ("Clear questions", "clear"),
        ("Not in the data, and says so", "unanswerable_declined"),
    ]
    full, y, parts = 620, 84, []

    def key(x: int, colour: str, label: str) -> str:
        return (
            f'<rect x="{x}" y="24" width="12" height="12" rx="3" fill="{colour}"/>'
            f'<text x="{x + 20}" y="35" class="l">{label}</text>'
        )

    for name, name_key in groups:
        parts.append(f'<text x="24" y="{y}" class="n">{name} <tspan class="s">({never[name_key]["n"]})</tspan></text>')
        for row, (value, colour) in enumerate([(never[name_key]["value"], NEVER), (asks[name_key]["value"], ASKS)]):
            top, width = y + 10 + row * 20, value * full
            bar = f"M24 {top}h{width - 4:.1f}a4 4 0 0 1 4 4v10a4 4 0 0 1 -4 4h-{width - 4:.1f}z"
            parts.append(f'<path d="{bar}" fill="{colour}"/>')
            parts.append(f'<text x="{24 + width + 8:.1f}" y="{top + 14}" class="v">{value:.1%}</text>')
        y += 78
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 {y - 20}" role="img" '
        f'aria-label="Correct answers with and without a clarifying question">'
        "<style>text{font-family:system-ui,'Segoe UI',Helvetica,Arial,sans-serif;fill:#16202b}"
        ".n{font-size:15px;font-weight:600}.s{font-weight:400;fill:#55616e}.v{font-size:14px;font-weight:600}"
        ".l{font-size:14px}</style>"
        f'<rect width="740" height="{y - 20}" rx="10" fill="#fff"/>'
        + key(24, NEVER, "Never asks")
        + key(140, ASKS, "Asks first")
        + "".join(parts)
        + "</svg>\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("engine", type=Path)
    args = parser.parse_args()
    data = page_data(*(json.loads(p.read_text(encoding="utf-8")) for p in (args.baseline, args.engine)))
    template = files("t2s.demo").joinpath("template.html").read_text(encoding="utf-8")
    # "<" is escaped so that no text in the data can close the script tag.
    page = template.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
    PAGE.write_text(page, encoding="utf-8", newline="\n")
    CHART.write_text(chart_svg(data), encoding="utf-8", newline="\n")
    print(f"Wrote {PAGE.as_posix()} ({len(page) // 1024} KB) and {CHART.as_posix()}")


if __name__ == "__main__":
    main()
