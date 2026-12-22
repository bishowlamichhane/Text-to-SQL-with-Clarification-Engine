"""Ask your own question, live:

    uv run python -m t2s.ask "How many orders did we have in November 2017?"
    uv run python -m t2s.ask --baseline "How many orders did we have in November 2017?"

Needs the database and an ANTHROPIC_API_KEY in .env. One question costs about a cent.
"""

import argparse
import sys

from t2s import pipeline
from t2s.config import Settings
from t2s.llm import LLM
from t2s.pipeline import Turn


def show(turn: Turn) -> None:
    print(f"\n{turn.text}")
    if turn.result is not None:
        for row in turn.result.rows[:10]:
            print("  " + " | ".join(str(value) for value in row))
        if len(turn.result.rows) > 10:
            print(f"  ... {len(turn.result.rows)} rows")
    if turn.sql:
        print(f"\nSQL: {turn.sql}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # the Windows console is cp1252
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("question")
    parser.add_argument("--baseline", action="store_true", help="answer without ever asking")
    args = parser.parse_args()

    settings = Settings()  # type: ignore[call-arg]
    llm = LLM(settings)
    if args.baseline:
        turn = pipeline.answer_directly(llm, settings, args.question)
    else:
        turn = pipeline.ask_or_answer(llm, settings, args.question)
        if turn.kind == "question":
            print(f"\n{turn.text}")
            for i, option in enumerate(turn.options, start=1):
                print(f"  {i}. {option.label}")
            reply = input("\nPick a number, or type what you meant: ").strip()
            if reply.isdigit() and 1 <= int(reply) <= len(turn.options):
                turn = pipeline.choose(turn, int(reply) - 1)
            else:
                turn = pipeline.answer_reply(llm, settings, args.question, turn, reply)
    show(turn)
    print(f"\nCost of this question: ${llm.run_usd:.4f}")


if __name__ == "__main__":
    main()
