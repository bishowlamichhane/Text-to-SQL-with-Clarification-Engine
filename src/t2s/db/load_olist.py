"""Download the Olist dataset, load it into Postgres and create the read-only role.

Run from the repo root, after `cp .env.example .env` and `docker compose up -d --wait`:

    uv run python -m t2s.db.load_olist

Safe to re-run. Steps:
1. Download the 9 CSVs from Kaggle with kagglehub (public dataset: no Kaggle account needed),
   unless data/raw already holds exactly the expected files.
2. Check every file's SHA-256 against SOURCE_FILES, so everyone loads byte-identical data.
   If Kaggle ever changes the data, this stops the load instead of silently changing every eval.
3. In ONE transaction: recreate schema `olist`, COPY each CSV, check every row count, then create or
   update the read-only role. Any failure rolls the whole load back, so there is never a half-loaded state.
"""

import hashlib
import sys
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

import kagglehub
import psycopg
from psycopg import sql
from pydantic import ValidationError

from t2s.config import Settings
from t2s.db.connect import admin_connection

KAGGLE_DATASET = "olistbr/brazilian-ecommerce"
SCHEMA = "olist"
BLOCK_SIZE = 1 << 20  # read and hash files 1 MiB at a time


@dataclass(frozen=True)
class SourceFile:
    csv_name: str
    table: str
    sha256: str
    rows: int


# Pinned on 2026-12-16 from Kaggle dataset version 2 (last updated 2021-10-01). See data/README.md.
# Order matters: parent tables are loaded before the tables whose foreign keys point at them.
SOURCE_FILES: tuple[SourceFile, ...] = (
    SourceFile(
        "olist_customers_dataset.csv",
        "customers",
        "983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2",
        99_441,
    ),
    SourceFile(
        "olist_sellers_dataset.csv",
        "sellers",
        "1f643d2b950373b85735e7794b20986f528d7a000432e7c6f9bcbb44d0846a0e",
        3_095,
    ),
    SourceFile(
        "product_category_name_translation.csv",
        "product_category_name_translation",
        "a81f0d1f27b27e7293f761bc79e3ce8f348ee39c4b3ed3e49bde38f478586278",
        71,
    ),
    SourceFile(
        "olist_products_dataset.csv",
        "products",
        "3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc",
        32_951,
    ),
    SourceFile(
        "olist_orders_dataset.csv",
        "orders",
        "8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf",
        99_441,
    ),
    SourceFile(
        "olist_order_items_dataset.csv",
        "order_items",
        "0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279",
        112_650,
    ),
    SourceFile(
        "olist_order_payments_dataset.csv",
        "order_payments",
        "4f713964f2815dbbaa40b9488268c55aac3627bfce5aa96cf58d1f3616de3cc0",
        103_886,
    ),
    SourceFile(
        "olist_order_reviews_dataset.csv",
        "order_reviews",
        "012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7",
        99_224,
    ),
    SourceFile(
        "olist_geolocation_dataset.csv",
        "geolocation",
        "b514f6fc991b9566aeba02aa5d67e2c3630f034b60a0e05aa0d082a3b66d88d6",
        1_000_163,
    ),
)


class LoadError(RuntimeError):
    """The data or the database is not in the expected state."""


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(BLOCK_SIZE):
            digest.update(block)
    return digest.hexdigest()


def files_with_wrong_content(data_dir: Path) -> list[str]:
    """Names of the expected CSVs that are missing from data_dir or whose checksum differs."""
    wrong = []
    for source in SOURCE_FILES:
        path = data_dir / source.csv_name
        if not path.is_file() or sha256_of(path) != source.sha256:
            wrong.append(source.csv_name)
    return wrong


def ensure_source_files(data_dir: Path) -> None:
    if not files_with_wrong_content(data_dir):
        print(f"Data: all {len(SOURCE_FILES)} CSVs already in {data_dir}, checksums match.")
        return

    print(f"Data: downloading {KAGGLE_DATASET} from Kaggle into {data_dir} ...")
    data_dir.mkdir(parents=True, exist_ok=True)
    kagglehub.dataset_download(KAGGLE_DATASET, output_dir=str(data_dir), force_download=True)

    still_wrong = files_with_wrong_content(data_dir)
    if still_wrong:
        raise LoadError(
            f"after downloading, these files are missing or differ from the pinned checksums: {still_wrong}. "
            "The dataset on Kaggle may have changed. Review the new data, then update SOURCE_FILES "
            "in this file and the table in data/README.md."
        )
    print("Data: downloaded, checksums match.")


def copy_csv(cur: psycopg.Cursor, path: Path, table: str) -> None:
    statement = sql.SQL("COPY {} FROM STDIN (FORMAT csv, HEADER true)").format(sql.Identifier(SCHEMA, table))
    # utf-8-sig drops the byte-order mark one of the files starts with.
    # Text mode turns Windows line endings (two of the files have them) into plain \n.
    with path.open("r", encoding="utf-8-sig") as f, cur.copy(statement) as copy:
        while block := f.read(BLOCK_SIZE):
            copy.write(block)


def check_row_counts(cur: psycopg.Cursor) -> None:
    wrong = []
    for source in SOURCE_FILES:
        cur.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(SCHEMA, source.table)))
        row = cur.fetchone()
        count = row[0] if row else -1
        print(f"  {source.table:<34} {count:>10,} rows")
        if count != source.rows:
            wrong.append(f"{source.table}: expected {source.rows:,}, got {count:,}")
    if wrong:
        raise LoadError(f"row counts differ from the source files: {wrong}")


def create_reader_role(cur: psycopg.Cursor, settings: Settings) -> None:
    """Create (or update) the login that runs model-generated SQL.

    The hard guarantee is the privileges: SELECT on the olist tables and nothing else. The read-only
    default and the statement timeout are extra layers, but a session could change them itself
    (e.g. `SET statement_timeout = 0`), so the executor built in M5 will also set them on every
    transaction and the SQL validator will reject SET and set_config().
    """
    cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (settings.reader_user,))
    role_exists = cur.fetchone() is not None
    names = {
        "role": sql.Identifier(settings.reader_user),
        "db": sql.Identifier(settings.postgres_db),
        "schema": sql.Identifier(SCHEMA),
        "password": sql.Literal(settings.reader_password.get_secret_value()),
        "timeout_ms": sql.Literal(settings.reader_statement_timeout_ms),
    }
    statements = [
        "ALTER ROLE {role} LOGIN PASSWORD {password}"
        if role_exists
        else "CREATE ROLE {role} LOGIN PASSWORD {password}",
        # Defaults applied to every new session of this role.
        "ALTER ROLE {role} SET default_transaction_read_only = on",
        "ALTER ROLE {role} SET statement_timeout = {timeout_ms}",
        "ALTER ROLE {role} SET search_path = {schema}",
        # Nobody but the owner may create objects: no temp tables, nothing in public.
        "REVOKE TEMPORARY ON DATABASE {db} FROM PUBLIC",
        "REVOKE CREATE ON SCHEMA public FROM PUBLIC",
        # What the reader may do: connect, and SELECT from the olist tables.
        "GRANT CONNECT ON DATABASE {db} TO {role}",
        "GRANT USAGE ON SCHEMA {schema} TO {role}",
        "GRANT SELECT ON ALL TABLES IN SCHEMA {schema} TO {role}",
    ]
    for statement in statements:
        cur.execute(sql.SQL(statement).format(**names))


def load(settings: Settings) -> None:
    schema_sql = files("t2s.db").joinpath("schema.sql").read_text(encoding="utf-8")
    with admin_connection(settings) as conn, conn.transaction(), conn.cursor() as cur:
        print(f"Database: recreating schema {SCHEMA!r} and loading {len(SOURCE_FILES)} tables ...")
        cur.execute(schema_sql)
        for source in SOURCE_FILES:
            copy_csv(cur, settings.data_dir / source.csv_name, source.table)
        check_row_counts(cur)
        create_reader_role(cur, settings)
        cur.execute("ANALYZE")  # fresh planner statistics after a bulk load
    print(f"Database: loaded. Read-only role {settings.reader_user!r} is ready.")


def main() -> int:
    try:
        settings = Settings()  # type: ignore[call-arg]  # values come from .env
    except ValidationError as err:
        print(f"Missing settings. Did you run `cp .env.example .env`?\n{err}", file=sys.stderr)
        return 2
    try:
        ensure_source_files(settings.data_dir)
        load(settings)
    except psycopg.OperationalError as err:
        print(
            f"Can't connect to Postgres. Is it running? (`docker compose up -d --wait`)\n{err}",
            file=sys.stderr,
        )
        return 1
    except psycopg.Error as err:
        print(f"Load failed inside the database; the transaction was rolled back: {err}", file=sys.stderr)
        return 1
    except LoadError as err:
        print(f"Load failed; the database was not changed: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
