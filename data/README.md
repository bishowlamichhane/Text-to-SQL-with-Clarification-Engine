# Data

## Source and licence

| | |
| --- | --- |
| **Dataset** | Brazilian E-Commerce Public Dataset by Olist |
| **Owner** | Olist |
| **Where** | Kaggle, [`olistbr/brazilian-ecommerce`](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) |
| **Licence** | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) (attribution, non-commercial, share-alike), as stated in the dataset's Kaggle metadata, checked 2026-12-16 |
| **Version** | Kaggle version 2, last updated 2021-10-01 |
| **Real or synthetic** | Real marketplace data published by Olist. **Nothing in this project is synthetic.** If synthetic data is ever added, it will be labelled synthetic here and everywhere it appears |

**Attribution:** "Brazilian E-Commerce Public Dataset by Olist", Olist, via Kaggle, licensed CC BY-NC-SA 4.0.

## Not committed

The CSVs are downloaded at setup into `data/raw/` (gitignored), by `uv run python -m t2s.db.load_olist`, with
`kagglehub`. The dataset is public, so no Kaggle account is needed. They are not committed because of the
licence (share-alike and non-commercial terms stay with the original source) and the size (9 CSVs, about
126 MB; a 42.6 MB download).

Anything derived from this data that we publish later (for example a demo database snapshot) must carry the
same licence and the attribution above.

## Pinned files

The loader checks each file's SHA-256 and row count and refuses to load anything else, so every eval run uses
byte-identical data. If Kaggle changes the dataset, the load stops with a message; review the new data, then
update this table and `SOURCE_FILES` in [src/t2s/db/load_olist.py](../src/t2s/db/load_olist.py).

| File | Table (`olist.`) | Rows | SHA-256 |
| --- | --- | ---: | --- |
| `olist_customers_dataset.csv` | `customers` | 99,441 | `983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2` |
| `olist_sellers_dataset.csv` | `sellers` | 3,095 | `1f643d2b950373b85735e7794b20986f528d7a000432e7c6f9bcbb44d0846a0e` |
| `product_category_name_translation.csv` | `product_category_name_translation` | 71 | `a81f0d1f27b27e7293f761bc79e3ce8f348ee39c4b3ed3e49bde38f478586278` |
| `olist_products_dataset.csv` | `products` | 32,951 | `3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc` |
| `olist_orders_dataset.csv` | `orders` | 99,441 | `8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf` |
| `olist_order_items_dataset.csv` | `order_items` | 112,650 | `0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279` |
| `olist_order_payments_dataset.csv` | `order_payments` | 103,886 | `4f713964f2815dbbaa40b9488268c55aac3627bfce5aa96cf58d1f3616de3cc0` |
| `olist_order_reviews_dataset.csv` | `order_reviews` | 99,224 | `012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7` |
| `olist_geolocation_dataset.csv` | `geolocation` | 1,000,163 | `b514f6fc991b9566aeba02aa5d67e2c3630f034b60a0e05aa0d082a3b66d88d6` |

## In the database

Schema `olist` in Postgres, defined in [src/t2s/db/schema.sql](../src/t2s/db/schema.sql). Column names are
exactly as in the CSVs, typos included (`product_name_lenght`), because the pipeline has to cope with the real
schema. Keys are only those the data actually satisfies (checked 2026-12-16).

## Known quirks (each one matters for text-to-SQL)

From the [profile of 2026-12-16](../docs/research/2026-12-16-olist-profile.txt) and the key checks:

- **Purchases run from 2016-09-04 to 2018-10-17.** Relative dates ("last month") need a fixed as-of date.
- **Timestamps have no time zone** in the source.
- **5 dates per order** (purchase, approved, handed to carrier, delivered, estimated delivery).
- **`customer_id` is per order**; `customer_unique_id` is the person (99,441 vs 96,096).
- **8 order statuses**, 96,478 delivered; 625 canceled and 609 unavailable.
- **775 orders have no items and 1 order has no payment**; 2,961 orders are paid in more than one payment row.
- **`price` excludes freight**; payments include it (and vouchers).
- **`review_id` is not unique** (814 duplicates); `(review_id, order_id)` is.
- **Category names are Portuguese.** 610 products have no category; 13 products use the 2 categories with no
  English translation (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`).
- **163 city names exist in more than one state.**
- **No cost column**: profit and margin can't be computed.
- Files: one starts with a UTF-8 byte-order mark and two use Windows line endings; the loader handles both.
