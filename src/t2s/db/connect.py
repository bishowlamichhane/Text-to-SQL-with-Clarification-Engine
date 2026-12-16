"""Database connections.

Two accounts, on purpose:
- admin_connection: owns the tables. Only the data loader uses it.
- reader_connection: SELECT-only. Anything that runs model-generated SQL must use this one.
"""

import psycopg

from t2s.config import Settings


def admin_connection(settings: Settings) -> psycopg.Connection:
    return psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        autocommit=True,  # transactions are opened explicitly with conn.transaction()
    )


def reader_connection(settings: Settings) -> psycopg.Connection:
    return psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.reader_user,
        password=settings.reader_password.get_secret_value(),
        autocommit=True,
    )
