-- Olist schema, recreated from scratch on every load (the loader runs this in one transaction).
--
-- Column names are kept exactly as in the source CSVs, typos included (product_name_lenght),
-- because the pipeline has to work with the real schema, not a tidied one.
-- Keys: only those the real data satisfies (checked 2026-12-16, see docs/research/).
-- Timestamps are TIMESTAMP WITHOUT TIME ZONE: the source gives no time zone.
-- Money is NUMERIC(10,2): every source value has at most 2 decimals and 5 integer digits.

DROP SCHEMA IF EXISTS olist CASCADE;
CREATE SCHEMA olist;

-- One row per ORDER, not per person: the same person gets a new customer_id for each order.
-- customer_unique_id identifies the person (99,441 customer_id vs 96,096 customer_unique_id).
CREATE TABLE olist.customers (
    customer_id              TEXT PRIMARY KEY,
    customer_unique_id       TEXT,
    customer_zip_code_prefix TEXT,  -- text: leading zeros matter
    customer_city            TEXT,
    customer_state           TEXT
);

CREATE TABLE olist.sellers (
    seller_id              TEXT PRIMARY KEY,
    seller_zip_code_prefix TEXT,
    seller_city            TEXT,
    seller_state           TEXT
);

-- Portuguese -> English category names. 2 categories used by products have no translation,
-- so there is no foreign key from products to this table.
CREATE TABLE olist.product_category_name_translation (
    product_category_name         TEXT PRIMARY KEY,
    product_category_name_english TEXT
);

CREATE TABLE olist.products (
    product_id                 TEXT PRIMARY KEY,
    product_category_name      TEXT,  -- Portuguese; NULL for 610 products
    product_name_lenght        INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty         INTEGER,
    product_weight_g           INTEGER,
    product_length_cm          INTEGER,
    product_height_cm          INTEGER,
    product_width_cm           INTEGER
);

-- Five different dates per order: which one "orders in November" means is a real ambiguity.
CREATE TABLE olist.orders (
    order_id                      TEXT PRIMARY KEY,
    customer_id                   TEXT REFERENCES olist.customers (customer_id),
    order_status                  TEXT,
    order_purchase_timestamp      TIMESTAMP,
    order_approved_at             TIMESTAMP,
    order_delivered_carrier_date  TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP
);

-- One row per item in an order. price excludes freight.
CREATE TABLE olist.order_items (
    order_id            TEXT REFERENCES olist.orders (order_id),
    order_item_id       INTEGER,
    product_id          TEXT REFERENCES olist.products (product_id),
    seller_id           TEXT REFERENCES olist.sellers (seller_id),
    shipping_limit_date TIMESTAMP,
    price               NUMERIC(10, 2),
    freight_value       NUMERIC(10, 2),
    PRIMARY KEY (order_id, order_item_id)
);

-- An order can be paid in several rows (e.g. card + voucher).
CREATE TABLE olist.order_payments (
    order_id             TEXT REFERENCES olist.orders (order_id),
    payment_sequential   INTEGER,
    payment_type         TEXT,
    payment_installments INTEGER,
    payment_value        NUMERIC(10, 2),
    PRIMARY KEY (order_id, payment_sequential)
);

-- review_id alone is not unique (814 duplicates in the source); (review_id, order_id) is.
CREATE TABLE olist.order_reviews (
    review_id               TEXT,
    order_id                TEXT REFERENCES olist.orders (order_id),
    review_score            INTEGER,
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    TIMESTAMP,
    review_answer_timestamp TIMESTAMP,
    PRIMARY KEY (review_id, order_id)
);

-- Zip-code prefix -> coordinates. Many rows per prefix, so no primary key.
CREATE TABLE olist.geolocation (
    geolocation_zip_code_prefix TEXT,
    geolocation_lat             DOUBLE PRECISION,
    geolocation_lng             DOUBLE PRECISION,
    geolocation_city            TEXT,
    geolocation_state           TEXT
);
