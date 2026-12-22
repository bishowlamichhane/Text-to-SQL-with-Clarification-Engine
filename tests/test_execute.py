"""run_select: a bad query is an answer about the query, a broken database is not (docs/issues/0001)."""

import psycopg
import pytest

from t2s.config import Settings
from t2s.db import execute
from t2s.db.execute import DatabaseUnavailableError, run_select

SETTINGS = Settings(postgres_password="x", reader_password="x", _env_file=None)  # type: ignore[call-arg]


def _failing_with(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    def connect(settings):
        raise error

    monkeypatch.setattr(execute, "reader_connection", connect)


@pytest.mark.parametrize("error", [psycopg.errors.DiskFull("no space left"), psycopg.OperationalError("refused")])
def test_a_broken_database_raises(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    _failing_with(monkeypatch, error)
    with pytest.raises(DatabaseUnavailableError):
        run_select(SETTINGS, "SELECT 1")


@pytest.mark.parametrize("error", [psycopg.errors.UndefinedColumn("no such column"), psycopg.errors.QueryCanceled("t")])
def test_a_bad_query_is_returned_as_an_error(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    _failing_with(monkeypatch, error)
    assert not run_select(SETTINGS, "SELECT 1").ok


def test_unsafe_sql_never_reaches_the_database(monkeypatch: pytest.MonkeyPatch) -> None:
    _failing_with(monkeypatch, AssertionError("the database was contacted"))
    assert run_select(SETTINGS, "DROP TABLE orders").error.startswith("blocked")  # type: ignore[union-attr]
