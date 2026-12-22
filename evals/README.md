# Eval set and harness

`data/olist_v1.jsonl`: 120 questions about the Olist database. 48 ambiguous, 54 clear, 18 unanswerable, split evenly into
**dev** (for tuning) and **test** (frozen, run at milestone gates only). The split is a seeded shuffle within each
category and ambiguity type.

Written on 2026-12-22 by the project session (Claude Opus 5.6). The systems being tested run on the same model, so the
author and the engine may share blind spots about which readings exist. Two safeguards: Bishow reviews every ambiguous
label ([REVIEW.md](REVIEW.md)), and every gold query is run against the database.

## Labelling guide

- **Ambiguous:** two or more readings a sensible colleague could mean, *and* they give different answers on this data.
- **Clear:** the wording or the conventions in [schema_doc.md](../src/t2s/schema_doc.md) leave one answer. Some look
  ambiguous but every reading gives the same result (`ambiguity_type: agrees`): asking there is a mistake.
- **Unanswerable:** the data isn't in the database. The right behaviour is to say what is missing.
- `intended` is the reading most people would mean. `also_accept` lists equally right ways to compute one reading,
  such as delivery time in exact or calendar days.

## Commands

```bash
uv run python -m t2s.evals.check_items                              # free: every gold query runs, readings differ
uv run python -m t2s.evals.run --system oracle --split dev          # free: the scorer must give 100%
uv run python -m t2s.evals.run --system baseline --split dev        # about $0.25
uv run python -m t2s.evals.run --system engine --split dev          # about $0.40
uv run python -m t2s.evals.report evals/results/A.json evals/results/B.json
uv run python -m t2s.evals.report evals/results/A.json --failures   # error analysis
uv run python -m t2s.spend                                          # total API spend and the cap
```

## How ambiguous questions are scored

Each one is scored once for every reading the user could have meant.

- **Any reading:** the average over all readings. A system that never asks can't reach 100% here, because one answer
  can't match two meanings. On dev its ceiling is 46.9%.
- **Intended:** the user means the most common reading. This is the view that is kindest to the baseline.

`results/*-engine-test-clr-053-readings.json` holds the two readings behind one question the engine answered without
asking. The run file stores only their count; a test runs both queries again.

Data: Olist, CC BY-NC-SA 4.0. The questions and results derived from it carry the same licence.
