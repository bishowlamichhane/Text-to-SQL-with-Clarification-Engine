"""Write evals/REVIEW.md, the sheet a person uses to check every ambiguous label:

uv run python -m t2s.evals.review_sheet
"""

from pathlib import Path

from t2s.config import Settings
from t2s.db.execute import QueryResult, run_select
from t2s.evals.items import dataset_version, load_items

OUT = Path("evals/REVIEW.md")
REVIEWED = "Bishow, 2026-12-22, dataset version `0f7517ddda`: all 48 accepted, no changes"


def answer(result: QueryResult) -> str:
    def cell(value: object) -> str:
        if isinstance(value, int):
            return f"{value:,}"
        try:
            return f"{float(str(value)):,.2f}"
        except ValueError:
            text = str(value)
            return text[:8] + "…" if len(text) == 32 else text  # Olist ids are 32 characters long

    return "; ".join(", ".join(cell(v) for v in row) for row in result.rows[:5])


def main() -> None:
    settings = Settings()  # type: ignore[call-arg]
    items = [item for item in load_items() if item.category == "ambiguous"]
    lines = [
        "# Review: the ambiguous questions",
        "",
        f"Dataset version `{dataset_version()}`. For each question: could a real person mean each of these? Is the",
        "**bold** one what most people would mean? Is an obvious meaning missing?",
        "",
        f"Reviewed by: {REVIEWED}",
        "",
        "| # | Question | Possible meanings and their answers |",
        "| --- | --- | --- |",
    ]
    for item in items:
        meanings = []
        for reading in item.interpretations:
            text = f"{reading.description}: `{answer(run_select(settings, reading.gold_sql))}`"
            meanings.append(f"**{text}**" if reading.id == item.intended else text)
        lines.append(f"| {item.id[-2:]} | {item.question} | {'<br>'.join(meanings)} |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUT.as_posix()}: {len(items)} questions")


if __name__ == "__main__":
    main()
