# Decisions (ADRs)

One file per decision that shapes the project. Bishow decides; the reason is recorded **in his own words**.

| # | Decision | Status | Date |
| --- | --- | --- | --- |
| [0001](0001-dataset-olist.md) | D1 Dataset: Olist Brazilian e-commerce | Provisional: to confirm | 2026-12-16 |
| [0002](0002-engine-postgresql.md) | D2 Engine: PostgreSQL 18 in Docker | Provisional: to confirm | 2026-12-16 |
| [0003](0003-models-claude-first.md) | D3 Models: Claude now, Ollama comparison later | Accepted | 2026-12-16 |
| [0004](0004-orchestration-plain-python.md) | D4 Orchestration: plain Python + Pydantic | Provisional: to confirm | 2026-12-16 |

Still open (CLAUDE.md §5): D5 evals and tracing (M1), D6 simulated user (M1), D7 clarification policy (M4),
D8 showcase format (M5).

## Template

```markdown
# NNNN. Title

- **Status:** Proposed | Accepted | Superseded by NNNN
- **Date:** YYYY-MM-DD
- **Decided by:** Bishow

## Context
What forces the decision. Facts, each with its source.

## Options considered
For each: what it is, what it gives, what it costs.

## Decision
What we chose, and its exact scope.

## Bishow's reason (his words)
> ...

## Trade-offs accepted
What we gave up, in numbers where possible.

## We'll know this was wrong if…
Observable signals, ideally tied to an eval run.

## Sources
Links checked on the date above.
```
