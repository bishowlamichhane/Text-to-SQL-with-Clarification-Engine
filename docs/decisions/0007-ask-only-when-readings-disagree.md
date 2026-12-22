# 0007. Ask only when the readings give different answers (D7)

- **Status:** Accepted, pending Bishow's confirmation in his own words
- **Date:** 2026-12-22
- **Decided by:** the project session (delegated, see 0005)

## Context

An engine that always asks gets a high accuracy for the wrong reason, and annoys people (CLAUDE.md §2).

## Options considered

1. **Never ask:** the baseline.
2. **Ask whenever the question looks ambiguous:** simple, but it asks even when every reading gives the same answer.
3. **Ask only when the readings disagree:** write SQL for each reading, run them all, and ask only if the results
   differ.
4. **Assume and disclose:** answer the likeliest reading and mention the others. No waiting, but the user has to notice.

## Decision

Option 3, in **one** model call: it lists up to 4 readings, each with its SQL. The options shown are those readings, so
a click is answered at once from a query that has already run.

## Trade-offs accepted (dev split, [run](../../evals/results/20261222T143602-engine-dev.json))

- $0.0059 per question instead of $0.0037.
- Slower on hard questions: p95 to the first response is 6.9 s instead of 4.1 s. The median is the same, about 2.1 s.
- It can only ask about readings it thinks of. It missed 3 of 24 ambiguous questions.

On the test split ([run](../../evals/results/20261222T153447-engine-test.json)): $0.0065 against $0.0038, p95 5.8 s against 3.1 s, 6 of 24 missed, 1 of 27 needless
questions.

## We'll know this was wrong if…

The unnecessary-question rate on clear questions goes above 10%, or the missed ambiguous questions stop being rare.
