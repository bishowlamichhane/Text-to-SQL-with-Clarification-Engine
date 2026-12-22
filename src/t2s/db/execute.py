"""Run one checked SELECT as the read-only role, with a time limit and a row cap."""

import time
from dataclasses import dataclass, field
from typing import Any

import psycopg

from t2s.config import Settings
from t2s.db.connect import reader_connection
from t2s.sql_guard import UnsafeSqlError, check_select

MAX_ROWS = 1000


@dataclass(frozen=True)
class QueryResult:
    columns: list[str] = field(default_factory=list)
    rows: list[tuple[Any, ...]] = field(default_factory=list)
    ms: float = 0.0
    truncated: bool = False
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


# SQLSTATE classes that are the server's fault, not the query's: connection, resources, shutdown, system error.
SERVER_FAULTS = ("08", "53", "57P", "58")


class DatabaseUnavailableError(RuntimeError):
    """The database itself failed. Says nothing about the SQL, so an eval must not score it as a wrong answer."""


def run_select(settings: Settings, sql: str) -> QueryResult:
    """A bad query comes back in `error`. A broken database raises DatabaseUnavailableError."""
    started = time.perf_counter()

    def elapsed_ms() -> float:
        return round((time.perf_counter() - started) * 1000, 1)

    try:
        check_select(sql)
    except UnsafeSqlError as err:
        return QueryResult(error=f"blocked: {err}", ms=elapsed_ms())
    try:
        with reader_connection(settings) as conn, conn.transaction(), conn.cursor() as cur:
            # Set again on every transaction: the role defaults could be changed by a session.
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute(f"SET LOCAL statement_timeout = {int(settings.reader_statement_timeout_ms)}")
            cur.execute(sql)  # type: ignore[arg-type]
            columns = [c.name for c in cur.description or []]
            rows = cur.fetchmany(MAX_ROWS + 1)
    except psycopg.Error as err:
        if err.sqlstate is None or err.sqlstate.startswith(SERVER_FAULTS):
            raise DatabaseUnavailableError(str(err).strip()) from err
        return QueryResult(error=f"database: {str(err).splitlines()[0]}", ms=elapsed_ms())
    return QueryResult(columns, rows[:MAX_ROWS], elapsed_ms(), truncated=len(rows) > MAX_ROWS)
