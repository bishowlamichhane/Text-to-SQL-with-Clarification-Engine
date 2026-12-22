"""The person on the other side of the clarifying question, played automatically (ADR 0006).

`ask_model`: a small model that knows only what the user meant, in words. It sees the option labels, never the SQL
or the results, so a confusing label costs the engine points, as it would with a real person.
`by_result`: a rule that picks the option whose result equals gold. It is free and can't misread a label. It
shows whether the right option was offered at all, and cross-checks the model's picks.
"""

from pydantic import BaseModel

from t2s import prompts
from t2s.compare import answers_match
from t2s.db.execute import QueryResult
from t2s.llm import LLM, SMALL_MODEL, Usage
from t2s.pipeline import Turn


class Pick(BaseModel):
    choice: int


def ask_model(llm: LLM, question: str, meant: str, turn: Turn) -> tuple[int | None, Usage]:
    """Index of the option picked, or None for "none of these"."""
    options = "\n".join(f"{i}. {option.label}" for i, option in enumerate(turn.options, start=1))
    reply = llm.ask(
        model=SMALL_MODEL,
        system=prompts.SIMULATED_USER,
        user=f"Your question: {question}\nWhat you meant: {meant}\n\nThe assistant asks: {turn.text}\n{options}",
        schema=Pick,
        effort="low",
        purpose="simulated-user",
    )
    choice = reply.value.choice
    return (choice - 1 if 1 <= choice <= len(turn.options) else None), reply.usage


def by_result(turn: Turn, accepted: list[QueryResult]) -> int | None:
    for i, option in enumerate(turn.options):
        if any(answers_match(option.result, gold) for gold in accepted):
            return i
    return None
