"""Learning demo: what Pydantic does. No AI call and no API key needed.

From M4, we will ask Claude "is this question ambiguous?" and want its answer in a fixed shape. Pydantic is
how we declare that shape and reject any answer that doesn't fit, before it reaches the next stage.

Below are three made-up answers, written as JSON text as if a model had returned them. One fits the shape and
two don't. The `AmbiguityCheck` model is a teaching sketch, not the final M4 design.

Run:  uv run python scripts/learn/pydantic_demo.py
"""

from typing import Literal

from pydantic import BaseModel, ValidationError


class AmbiguityCheck(BaseModel):
    """The shape we expect back. Each line is a rule Pydantic enforces."""

    is_ambiguous: bool  # must be true or false: "maybe" is rejected
    ambiguity_type: Literal[
        "none", "vocabulary", "column", "time", "entity", "aggregation", "value", "join_path"
    ]  # must be one of these exact words: "colour" is rejected
    readings: list[str]  # must be a list of strings, not a single string


# "How many orders in November 2017?": the question you ran yourself (7,544 vs 4,670).
GOOD = '{"is_ambiguous": true, "ambiguity_type": "column", "readings": ["purchase date", "delivery date"]}'
MISSING_FIELD = '{"ambiguity_type": "column", "readings": ["purchase date", "delivery date"]}'
WRONG_TYPES = '{"is_ambiguous": "maybe", "ambiguity_type": "colour", "readings": "purchase date"}'


def check(name: str, model_output: str) -> None:
    print(f"\n--- {name}")
    print(f"model said: {model_output}")
    try:
        result = AmbiguityCheck.model_validate_json(model_output)
    except ValidationError as err:
        print(f"REJECTED: {err.error_count()} problem(s)")
        for problem in err.errors():
            print(f"  field {problem['loc']}: {problem['msg']}")
        return
    # From here on, the code can trust the types: result.readings is a real list of strings.
    print("ACCEPTED")
    print(f"  result.is_ambiguous = {result.is_ambiguous}")
    print(f"  result.readings[1]  = {result.readings[1]!r}")


if __name__ == "__main__":
    check("1. a well-formed answer", GOOD)
    check("2. a field is missing", MISSING_FIELD)
    check("3. wrong types and an unknown category", WRONG_TYPES)
