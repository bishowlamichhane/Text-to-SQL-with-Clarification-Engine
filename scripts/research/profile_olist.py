"""Profile of the raw Olist CSVs: does the ambiguity in CLAUDE.md section 2 show up in real numbers?

Evidence for decision D1 (dataset). Reads the 9 CSVs straight from a folder with DuckDB, so it needs
no database set up and does not depend on the D2 (engine) decision.

Run (any OS, from the repo root; the data folder is wherever you downloaded the Kaggle dataset):
    uv run --no-project --python 3.12 --with duckdb python -X utf8 scripts/research/profile_olist.py <csv-folder>

Output of the first run: docs/research/2026-12-16-olist-profile.txt
"""

import sys
from pathlib import Path

import duckdb

data = Path(sys.argv[1])
con = duckdb.connect()
for csv in sorted(data.glob("*.csv")):
    name = csv.stem.replace("olist_", "").replace("_dataset", "")
    con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_csv_auto('{csv.as_posix()}')")


def show(title: str, sql: str) -> None:
    print(f"\n## {title}")
    print(con.sql(sql))


show(
    "Row counts",
    """
SELECT 'customers' t, count(*) n FROM customers UNION ALL
SELECT 'geolocation', count(*) FROM geolocation UNION ALL
SELECT 'order_items', count(*) FROM order_items UNION ALL
SELECT 'order_payments', count(*) FROM order_payments UNION ALL
SELECT 'order_reviews', count(*) FROM order_reviews UNION ALL
SELECT 'orders', count(*) FROM orders UNION ALL
SELECT 'products', count(*) FROM products UNION ALL
SELECT 'sellers', count(*) FROM sellers UNION ALL
SELECT 'product_category_name_translation', count(*) FROM product_category_name_translation
""",
)

show("Orders columns", "DESCRIBE orders")

show(
    "Purchase date range",
    """
SELECT min(order_purchase_timestamp) first, max(order_purchase_timestamp) last FROM orders
""",
)

show(
    "Order status mix (does 'orders' include canceled?)",
    """
SELECT order_status, count(*) n FROM orders GROUP BY 1 ORDER BY n DESC
""",
)

show(
    "Column ambiguity: orders in Nov 2017 by which date?",
    """
SELECT
  count(*) FILTER (WHERE date_trunc('month', order_purchase_timestamp) = DATE '2017-11-01') AS by_purchase,
  count(*) FILTER (WHERE date_trunc('month', order_approved_at) = DATE '2017-11-01') AS by_approved,
  count(*) FILTER (WHERE date_trunc('month', order_delivered_carrier_date) = DATE '2017-11-01') AS by_shipped,
  count(*) FILTER (WHERE date_trunc('month', order_delivered_customer_date) = DATE '2017-11-01') AS by_delivered
FROM orders
""",
)

show(
    "Vocabulary ambiguity: 'revenue' for orders purchased in Nov 2017",
    """
WITH o AS (SELECT order_id, order_status FROM orders
           WHERE date_trunc('month', order_purchase_timestamp) = DATE '2017-11-01')
SELECT
  round((SELECT sum(price) FROM order_items i JOIN o USING (order_id)), 2) AS items_price,
  round((SELECT sum(price + freight_value) FROM order_items i JOIN o USING (order_id)), 2) AS price_plus_freight,
  round((SELECT sum(payment_value) FROM order_payments p JOIN o USING (order_id)), 2) AS payments,
  round((SELECT sum(price) FROM order_items i JOIN o USING (order_id) WHERE o.order_status = 'delivered'), 2) AS items_price_delivered_only
""",
)

show(
    "Entity ambiguity: how many customers?",
    """
SELECT count(DISTINCT customer_id) AS customer_ids, count(DISTINCT customer_unique_id) AS unique_people FROM customers
""",
)

show(
    "Join-path ambiguity: order items where seller state != customer state",
    """
SELECT count(*) AS items,
       count(*) FILTER (WHERE s.seller_state <> c.customer_state) AS cross_state,
       round(100.0 * count(*) FILTER (WHERE s.seller_state <> c.customer_state) / count(*), 1) AS pct_cross_state
FROM order_items i
JOIN sellers s USING (seller_id)
JOIN orders o USING (order_id)
JOIN customers c USING (customer_id)
""",
)

show(
    "Join-path ambiguity: 'sales in SP' by seller state vs customer state",
    """
SELECT
  round(sum(price) FILTER (WHERE s.seller_state = 'SP'), 2) AS by_seller_state,
  round(sum(price) FILTER (WHERE c.customer_state = 'SP'), 2) AS by_customer_state
FROM order_items i
JOIN sellers s USING (seller_id)
JOIN orders o USING (order_id)
JOIN customers c USING (customer_id)
""",
)

show(
    "Payments: orders paid in more than one payment row; payment types",
    """
SELECT (SELECT count(*) FROM (SELECT order_id FROM order_payments GROUP BY 1 HAVING count(*) > 1)) AS orders_multi_payment,
       (SELECT string_agg(DISTINCT payment_type, ', ') FROM order_payments) AS payment_types
""",
)

show(
    "Value ambiguity: city names that exist in more than one state",
    """
SELECT count(*) AS city_names_in_2plus_states FROM (
  SELECT customer_city FROM customers GROUP BY 1 HAVING count(DISTINCT customer_state) > 1)
""",
)

show(
    "Category names are Portuguese; translation coverage",
    """
SELECT count(DISTINCT p.product_category_name) AS categories,
       count(DISTINCT t.product_category_name_english) AS translated
FROM products p LEFT JOIN product_category_name_translation t USING (product_category_name)
""",
)

show("Products columns (is there any cost column? -> 'profit' is unanswerable)", "DESCRIBE products")
show("Order items columns", "DESCRIBE order_items")
