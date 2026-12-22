"""Check model-written SQL before it reaches the database.

This is the outer layer. The hard guarantee is still the database role, which can only SELECT (see
tests/test_database.py). The guard gives a clear error early and blocks what privileges can't, such as a
query that switches its own time limit off with set_config().
"""

import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {
    "customers",
    "sellers",
    "product_category_name_translation",
    "products",
    "orders",
    "order_items",
    "order_payments",
    "order_reviews",
    "geolocation",
}
FORBIDDEN_NODES = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Into, exp.Lock)
# set_config changes session limits; the pg_ and dblink families reach files, sleep, locks or other servers.
FORBIDDEN_FUNCTIONS = {"set_config", "current_setting", "query_to_xml", "database_to_xml"}
FORBIDDEN_PREFIXES = ("pg_", "lo_", "dblink")


class UnsafeSqlError(ValueError):
    """The SQL is not a single read-only query over the Olist tables."""


def check_select(sql: str) -> None:
    """Raise UnsafeSqlError unless `sql` is exactly one SELECT over the allowed tables."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except sqlglot.errors.SqlglotError as err:
        raise UnsafeSqlError(f"not valid SQL: {err}") from err
    if len(statements) != 1:
        raise UnsafeSqlError(f"expected one statement, got {len(statements)}")
    tree = statements[0]
    if not isinstance(tree, exp.Query):
        raise UnsafeSqlError(f"only SELECT is allowed, got {tree.key.upper()}")
    if tree.find(*FORBIDDEN_NODES):
        raise UnsafeSqlError("the query tries to write or lock data")

    for func in tree.find_all(exp.Func):
        name = (func.name if isinstance(func, exp.Anonymous) else func.sql_name()).lower()
        if name in FORBIDDEN_FUNCTIONS or name.startswith(FORBIDDEN_PREFIXES):
            raise UnsafeSqlError(f"function not allowed: {name}")

    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        name, schema = table.name.lower(), table.db.lower()
        if not name:  # a function used as a table, e.g. generate_series(...); checked above
            continue
        if not schema and name in cte_names:
            continue
        if schema not in ("", "olist") or name not in ALLOWED_TABLES:
            raise UnsafeSqlError(f"table not allowed: {table.sql()}")
