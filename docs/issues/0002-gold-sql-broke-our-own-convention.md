# 0002. The gold SQL broke a rule we gave the models

- **Found:** 2026-12-22, error analysis of the first dev runs
- **Status:** fixed

## Symptom

Clear questions scored only 77.8% (baseline) and 74.1% (engine). Every failure was off by a tiny amount, for example
16,003,842.91 against a gold value of 16,008,872.12.

## Root cause

The shared data notes said: "Today is Friday 31 August 2018. **Ignore the few records dated later.**" Both systems
obeyed and filtered on `order_purchase_timestamp < '2018-09-01'`. The gold SQL didn't. The models were right by our own
rule and were marked wrong.

## Fix

One line of [schema_doc.md](../../src/t2s/schema_doc.md), which both systems share, now says that later records count
like any others unless the question asks about a period. **No label was changed**, and neither system's own
instructions were touched.

## Result (dev split, 60 questions)

| | Baseline before | Baseline after | Engine before | Engine after |
| --- | --- | --- | --- | --- |
| Clear | 77.8% (21/27) | 100% (27/27) | 74.1% (20/27) | 100% (27/27) |
| Ambiguous, average over every reading | 40.6% | 46.9% | 75.0% | 93.8% |

Runs: before [baseline](../../evals/results/20261222T143340-baseline-dev.json),
[engine](../../evals/results/20261222T143408-engine-dev.json); after
[baseline](../../evals/results/20261222T143540-baseline-dev.json),
[engine](../../evals/results/20261222T143602-engine-dev.json).

## What it taught us

Low scores can be the eval's fault. Read the failures before touching a prompt: tuning the prompt here would have
taught the models to break our own rule.
