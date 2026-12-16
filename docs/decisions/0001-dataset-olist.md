# 0001. Dataset: Olist Brazilian e-commerce (D1)

- **Status:** Provisional. Bishow picked the recommended option on 2026-12-16 before it had been explained to him; he will confirm or change it once taught (CLAUDE.md §13.1)
- **Date:** 2026-12-16
- **Decided by:** Bishow

## Context

The project has to show that ambiguous questions produce confident wrong answers, and that asking one
question fixes that. If the dataset has no natural ambiguity, we would have to invent it, and the result
would prove little. The data also has to be licensed for this use (CLAUDE.md §3, rule 8).

Before deciding, we downloaded Olist and profiled the raw CSVs
([script](../../scripts/research/profile_olist.py), [output](../research/2026-12-16-olist-profile.txt)).
The same question gives materially different answers depending on the reading:

| Question | Reading A | Reading B |
| --- | --- | --- |
| "Orders in Nov 2017" | 7,544 by purchase date | 4,670 by delivery date (also 7,395 approved, 6,637 shipped) |
| "Revenue, Nov 2017" | R$1,010,271.37 item price | R$1,179,143.77 price + freight; R$1,194,882.80 payments |
| "How many customers" | 99,441 `customer_id` | 96,096 `customer_unique_id` |
| "Sales in SP" | R$8,753,396.21 by seller's state | R$5,202,955.05 by customer's state |
| "Profit by category" | no cost column anywhere: unanswerable | |

Also: 8 order statuses (does "orders" include the 625 canceled?), 2,961 orders paid in more than one
payment row, 163 city names that exist in two or more states, Portuguese category names.

## Options considered

1. **Olist** ([Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)). Real marketplace data:
   9 tables, 99,441 orders, purchases from 2016-09-04 to 2018-10-17. Licence **CC BY-NC-SA 4.0**
   (from Kaggle's dataset metadata). Downloads without a Kaggle account (tested with `kagglehub`).
2. **Chinook / Northwind.** Chinook is MIT-licensed
   ([repo](https://github.com/lerocha/chinook-database)), small and familiar. Little natural ambiguity, so we
   would have to invent it, which is the mentor's main warning.
3. **Synthetic schema.** Full control over every ambiguity type; must be labelled synthetic everywhere. The
   least credible: "you designed the problem to fit your solution".
4. **A public ambiguity benchmark as an outside check** (an addition to one of the above, not instead of it):
   - **AmbiQT** (Bhaskar et al., EMNLP 2023): repo is [MIT](https://github.com/testzer0/AmbiQT), built on
     Spider, 4 ambiguity types (column synonyms, table synonyms, join, precomputed aggregates), two SQL
     readings per question.
   - **AMBROSIA** (Saparina & Lapata, NeurIPS 2024 Datasets & Benchmarks): the paper's datasheet says
     CC BY 4.0, but the [project site](https://ambrosia-benchmark.github.io/) says "All rights reserved",
     serves the data behind a password, and asks people not to upload it to GitHub. The licence is unclear.

## Decision

Olist is the project's only database. Whether to add an outside benchmark is **deferred to M4**, when the
engine exists. If we do, check the Spider licence for AmbiQT and resolve AMBROSIA's licence conflict first.

## Bishow's reason (his words)

> _Pending: Bishow to write one or two sentences._

## Trade-offs accepted

- **Licence: non-commercial, share-alike, attribution.** Fine for a portfolio. The data is never committed;
  the loader downloads it. Anything derived from it that we publish (e.g. a demo database snapshot) must carry
  the same licence and the attribution. This data can't back a commercial product.
- **The data stops in October 2018.** "Last month" means nothing relative to today, so the eval set needs a
  fixed "as-of" date convention (a labelling-guide decision for M1).
- **Portuguese category names**, with 2 of the 73 used categories missing from the translation table (13
  products). Value questions need the translation; a real-world wrinkle, not a blocker.
- **One domain.** Results may not generalise beyond e-commerce; the optional outside benchmark at M4 addresses
  this.
- **Kaggle dependency.** If Kaggle changes or removes the dataset, setup breaks. The loader pins every file by
  SHA-256 and refuses anything else, so changed data can't silently shift eval results.

## We'll know this was wrong if…

- While writing the M1 eval set, we can't find about 40 natural ambiguous questions across at least 5 of the 9
  ambiguity types in CLAUDE.md §2 without forcing them.
- For most ambiguous items, the different readings return the same result (then ambiguity wouldn't matter in
  practice). Measured at M1, when every ambiguous item has gold SQL for each reading.
- The licence blocks the demo plan at M5/M6.

## Sources

- Kaggle dataset metadata (licence, size, versions):
  <https://www.kaggle.com/api/v1/datasets/view/olistbr/brazilian-ecommerce>, checked 2026-12-16.
- CC BY-NC-SA 4.0: <https://creativecommons.org/licenses/by-nc-sa/4.0/>
- AmbiQT paper: <https://aclanthology.org/2023.emnlp-main.436>; AMBROSIA paper:
  <https://arxiv.org/abs/2406.19073>
