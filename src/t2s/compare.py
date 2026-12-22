"""Do two query results give the same answer?

Used in two places: the engine (do the candidate readings disagree?) and the eval (does the answer equal gold?).
Rows are compared as a multiset, so row order never matters. Column names and column order don't matter either.
"""

import datetime as dt
import math
from collections import Counter
from decimal import Decimal
from itertools import permutations
from typing import Any

from t2s.db.execute import QueryResult

DECIMAL_TOLERANCE = 0.01  # two non-whole numbers this close count as equal (gold may be rounded to cents)


def normalise(value: Any) -> Any:
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, dt.timedelta):
        return value.total_seconds() / 86400  # days
    if isinstance(value, (int, float, Decimal)):
        return float(value)
    if isinstance(value, (dt.datetime, dt.date)):
        text = value.strftime("%Y-%m-%d")
        return text[:7] if text.endswith("-01") else text  # a month start and 'YYYY-MM' are the same month
    text = str(value).strip().casefold()
    if len(text) == 10 and text[4] == "-" and text.endswith("-01"):
        return text[:7]
    return text


def values_equal(a: Any, b: Any) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        if a.is_integer() and b.is_integer():
            return a == b
        return math.isclose(a, b, rel_tol=0, abs_tol=DECIMAL_TOLERANCE)
    return a == b


def _rows_equal(left: list[tuple], right: list[tuple]) -> bool:
    if len(left) != len(right):
        return False
    if Counter(left) == Counter(right):
        return True
    unmatched = list(right)
    for row in left:
        for i, other in enumerate(unmatched):
            if all(values_equal(a, b) for a, b in zip(row, other, strict=True)):
                del unmatched[i]
                break
        else:
            return False
    return True


def _is_single_number(rows: list[tuple]) -> bool:
    return len(rows) == 1 and len(rows[0]) == 1 and isinstance(rows[0][0], float)


def answers_match(predicted: QueryResult, gold: QueryResult) -> bool:
    """True if some choice of predicted columns equals the gold columns.

    Extra columns are fine (a state plus its count, when only the state was asked), with one exception: when
    gold is a single number, a second number in the prediction fails. Otherwise a query could return every
    reading side by side and always be "right".
    """
    if not predicted.ok or not gold.ok or predicted.truncated:
        return False
    pred = [tuple(normalise(v) for v in row) for row in predicted.rows]
    want = [tuple(normalise(v) for v in row) for row in gold.rows]
    if len(pred) != len(want):
        return False
    if not want:
        return True
    if _is_single_number(want) and sum(isinstance(v, float) for v in pred[0]) != 1:
        return False
    width = len(want[0])
    if len(pred[0]) < width or len(pred[0]) > 8:
        return False
    return any(
        _rows_equal([tuple(row[i] for i in choice) for row in pred], want)
        for choice in permutations(range(len(pred[0])), width)
    )


def same_result(a: QueryResult, b: QueryResult) -> bool:
    """Stricter check for the engine: the two readings give the user the same answer."""
    return answers_match(a, b) or answers_match(b, a)
