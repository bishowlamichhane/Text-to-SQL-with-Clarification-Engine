"""The grader: what counts as the same answer. No database needed."""

import datetime as dt
from decimal import Decimal

from t2s.compare import answers_match
from t2s.db.execute import QueryResult


def result(*rows: tuple, **kw) -> QueryResult:
    return QueryResult([f"c{i}" for i in range(len(rows[0]) if rows else 0)], list(rows), **kw)


def test_row_order_and_column_order_do_not_matter() -> None:
    assert answers_match(result((2, "b"), (1, "a")), result(("a", 1), ("b", 2)))


def test_missing_repeated_or_extra_rows_fail() -> None:
    gold = result(("a",), ("b",))
    assert not answers_match(result(("a",)), gold)
    assert not answers_match(result(("a",), ("a",)), gold)
    assert not answers_match(result(("a",), ("b",), ("c",)), gold)


def test_counts_must_be_exact_and_averages_within_a_cent() -> None:
    assert not answers_match(result((7545,)), result((7544,)))
    assert answers_match(result((Decimal("137.754"),)), result((137.75,)))
    assert not answers_match(result((137.80,)), result((137.75,)))


def test_an_extra_descriptive_column_is_fine() -> None:
    assert answers_match(result(("SP", 41746)), result(("SP",)))


def test_two_numbers_cannot_hedge_a_single_number_question() -> None:
    assert not answers_match(result((7544, 4670)), result((7544,)))


def test_month_as_date_equals_month_as_text() -> None:
    assert answers_match(result((dt.datetime(2018, 1, 1),)), result(("2018-01",)))
    assert not answers_match(result(("2018-02",)), result(("2018-01",)))


def test_errors_empty_and_truncated_results_never_match() -> None:
    gold = result((1,))
    assert not answers_match(QueryResult(error="boom"), gold)
    assert not answers_match(result(), gold)
    assert not answers_match(result((1,), truncated=True), gold)
