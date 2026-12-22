# 0005. Evals: our own small harness (D5)

- **Status:** Accepted, pending Bishow's confirmation in his own words
- **Date:** 2026-12-22
- **Decided by:** the project session. Bishow delegated delivery that day ("take over this project delivery")

## Context

The headline is a with/without comparison, so both systems must be scored by the same code, on the same items, with
every number traceable to a file (CLAUDE.md §3, rule 3).

## Options considered

1. **Own harness:** about 400 lines of Python. Every rule can be read and explained. We build the reports ourselves.
2. **LangSmith or Langfuse:** ready dashboards and tracing. An account or a server for reviewers, and the scoring rules
   for "one question, several right answers" would still be ours to write.
3. **LLM as judge:** not needed. Answers are compared by running SQL, which is exact.

## Decision

Option 1. Results are compared by value (`compare.py`). Two fake systems check the scorer: `oracle` must score 100%
and `null` 0%. Tracing is postponed to M5.

## Trade-offs accepted

No dashboard and no per-request trace viewer yet. An exact comparison can reject a right answer in an unexpected
format, so failures are read by hand after every run.

## We'll know this was wrong if…

Error analysis keeps finding right answers marked wrong.
