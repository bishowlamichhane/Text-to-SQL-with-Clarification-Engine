"""The guard lets ordinary analytics SQL through and stops everything else. No database needed."""

import pytest

from t2s.sql_guard import UnsafeSqlError, check_select

ALLOWED = {
    "simple": "SELECT count(*) FROM orders",
    "schema_qualified": "SELECT count(*) FROM olist.orders;",
    "cte": "WITH x AS (SELECT * FROM orders) SELECT count(*) FROM x",
    "union": "SELECT customer_state FROM customers UNION SELECT seller_state FROM sellers",
    "subquery_window": "SELECT * FROM (SELECT seller_id, rank() OVER (ORDER BY sum(price)) r FROM order_items "
    "GROUP BY 1) t WHERE r < 5",
    "series": "SELECT d FROM generate_series(1, 3) AS d",
}
BLOCKED = {
    "delete": "DELETE FROM orders",
    "update": "UPDATE orders SET order_status = 'x'",
    "drop": "DROP TABLE orders",
    "two_statements": "SELECT 1; DROP TABLE orders",
    "write_inside_cte": "WITH gone AS (DELETE FROM orders RETURNING *) SELECT * FROM gone",
    "select_into": "SELECT * INTO copy FROM orders",
    "row_lock": "SELECT * FROM orders FOR UPDATE",
    "system_table": "SELECT * FROM pg_catalog.pg_authid",
    "system_table_unqualified": "SELECT * FROM pg_shadow",
    "other_schema": "SELECT * FROM information_schema.tables",
    "switch_off_time_limit": "SELECT set_config('statement_timeout', '0', false)",
    "sleep": "SELECT pg_sleep(60)",
    "read_file": "SELECT pg_read_file('/etc/passwd')",
    "set": "SET statement_timeout = 0",
    "copy": "COPY orders TO '/tmp/x'",
    "not_sql": "please drop everything",
    "empty": "",
}


@pytest.mark.parametrize("sql", ALLOWED.values(), ids=ALLOWED.keys())
def test_allows(sql: str) -> None:
    check_select(sql)


@pytest.mark.parametrize("sql", BLOCKED.values(), ids=BLOCKED.keys())
def test_blocks(sql: str) -> None:
    with pytest.raises(UnsafeSqlError):
        check_select(sql)
