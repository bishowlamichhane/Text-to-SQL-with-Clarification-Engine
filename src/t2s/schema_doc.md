# Database: Olist, a Brazilian online marketplace (PostgreSQL, schema `olist`)

customers: one row per order's customer record
- customer_id TEXT, primary key; a new one is created for every order
- customer_unique_id TEXT; the same person keeps the same value across orders
- customer_zip_code_prefix TEXT; first 5 digits
- customer_city TEXT; lower case, no accents, e.g. 'sao paulo', 'rio de janeiro'
- customer_state TEXT; two-letter code, e.g. 'SP', 'RJ', 'MG'

sellers
- seller_id TEXT, primary key
- seller_zip_code_prefix TEXT
- seller_city TEXT; lower case, no accents
- seller_state TEXT; two-letter code

orders
- order_id TEXT, primary key
- customer_id TEXT -> customers.customer_id
- order_status TEXT; one of delivered, shipped, canceled, unavailable, invoiced, processing, created, approved
- order_purchase_timestamp TIMESTAMP; when the customer placed the order
- order_approved_at TIMESTAMP; when the payment was approved
- order_delivered_carrier_date TIMESTAMP; when the seller handed the order to the carrier
- order_delivered_customer_date TIMESTAMP; when the customer received it
- order_estimated_delivery_date TIMESTAMP; the delivery date promised to the customer

order_items: one row per item in an order
- order_id TEXT -> orders.order_id
- order_item_id INTEGER; 1, 2, 3... within the order; primary key together with order_id
- product_id TEXT -> products.product_id
- seller_id TEXT -> sellers.seller_id
- shipping_limit_date TIMESTAMP; the seller's deadline for handing the item to the carrier
- price NUMERIC; item price in R$, freight not included
- freight_value NUMERIC; the item's freight in R$

order_payments: one row per payment; an order can have several
- order_id TEXT -> orders.order_id
- payment_sequential INTEGER; primary key together with order_id
- payment_type TEXT; one of credit_card, boleto, voucher, debit_card, not_defined
- payment_installments INTEGER
- payment_value NUMERIC; in R$

order_reviews
- review_id TEXT; not unique on its own, primary key together with order_id
- order_id TEXT -> orders.order_id
- review_score INTEGER; 1 to 5
- review_comment_title TEXT; often NULL
- review_comment_message TEXT; often NULL
- review_creation_date TIMESTAMP; when the survey was sent to the customer
- review_answer_timestamp TIMESTAMP; when the customer answered it

products
- product_id TEXT, primary key
- product_category_name TEXT; in Portuguese, NULL for some products
- product_name_lenght INTEGER; number of characters in the name (the name itself is not stored)
- product_description_lenght INTEGER; number of characters
- product_photos_qty INTEGER
- product_weight_g INTEGER
- product_length_cm INTEGER
- product_height_cm INTEGER
- product_width_cm INTEGER

product_category_name_translation
- product_category_name TEXT, primary key; Portuguese
- product_category_name_english TEXT; one of: {categories}

geolocation: many rows per zip code prefix
- geolocation_zip_code_prefix TEXT
- geolocation_lat DOUBLE PRECISION
- geolocation_lng DOUBLE PRECISION
- geolocation_city TEXT
- geolocation_state TEXT

# Company conventions

- Today is Friday 31 August 2018. A few records are dated later: count them like any others, unless the question
  asks about a period.
- An order counts whatever its status, unless the question mentions a status.
- Name product categories in English. Match a category the question names to the English names above.
- Weeks run from Monday to Sunday.
- Write a month as 'YYYY-MM'.
- Return only the columns the question asks for, and don't round the numbers.
