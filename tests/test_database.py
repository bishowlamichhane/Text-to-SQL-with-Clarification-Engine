"""Integration tests: the loaded database and the read-only role do what we claim.

Needs Postgres running and loaded:  docker compose up -d --wait  then  uv run python -m t2s.db.load_olist
Run:  uv run python -m pytest   (these tests are skipped, not failed, when Postgres is unreachable)
"""

import time
from collections.abc import Iterator

import psycopg
import pytest
from psycopg import errors, sql
from pydantic import ValidationError

from t2s.config import Settings
from t2s.db.connect import reader_connection
from t2s.db.load_olist import SOURCE_FILES

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def settings() -> Settings:
    try:
        return Settings()  # type: ignore[call-arg]
    except ValidationError:
        pytest.skip("no .env: run `cp .env.example .env`")


@pytest.fixture
def reader(settings: Settings) -> Iterator[psycopg.Connection]:
    try:
        conn = reader_connection(settings)
    except psycopg.OperationalError as err:
        pytest.skip(f"Postgres not reachable as the read-only role: {err}")
    with conn:
        yield conn


@pytest.mark.parametrize("source", SOURCE_FILES, ids=lambda s: s.table)
def test_table_has_every_source_row(reader: psycopg.Connection, source) -> None:
    # Unqualified table name: the reader's search_path points at the olist schema.
    row = reader.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(source.table))).fetchone()
    assert row == (source.rows,)


def test_reader_sessions_are_read_only_by_default(reader: psycopg.Connection) -> None:
    assert reader.execute("SHOW default_transaction_read_only").fetchone() == ("on",)
    with pytest.raises(errors.ReadOnlySqlTransaction):
        reader.execute("DELETE FROM orders")


# Defence in depth: even after the session switches its read-only default off,
# the privileges alone must block every write.
WRITES = {
    "insert": "INSERT INTO orders (order_id) VALUES ('x')",
    "update": "UPDATE orders SET order_status = 'x'",
    "delete": "DELETE FROM orders",
    "truncate": "TRUNCATE orders",
    "drop": "DROP TABLE orders",
    "alter": "ALTER TABLE orders ADD COLUMN x INTEGER",
    "create_in_olist": "CREATE TABLE olist.x (i INTEGER)",
    "create_in_public": "CREATE TABLE public.x (i INTEGER)",
    "create_temp": "CREATE TEMP TABLE x (i INTEGER)",
}


@pytest.mark.parametrize("statement", WRITES.values(), ids=WRITES.keys())
def test_privileges_block_writes_even_without_read_only_mode(
    reader: psycopg.Connection, statement: str
) -> None:
    reader.execute("SET default_transaction_read_only = off")
    with pytest.raises(errors.InsufficientPrivilege):
        reader.execute(statement)


def test_statement_timeout_stops_long_queries(reader: psycopg.Connection, settings: Settings) -> None:
    timeout_s = settings.reader_statement_timeout_ms / 1000
    started = time.monotonic()
    with pytest.raises(errors.QueryCanceled):
        reader.execute("SELECT pg_sleep(%s)", (timeout_s + 10,))
    assert time.monotonic() - started < timeout_s + 2
