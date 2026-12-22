# Decisions (ADRs)

One file per decision that shapes the project. Bishow decides; the reason is recorded **in his own words**.

| # | Decision | Status | Date |
| --- | --- | --- | --- |
| [0001](0001-dataset-olist.md) | D1 Dataset: Olist Brazilian e-commerce | Accepted (confirmed 2026-12-18) | 2026-12-16 |
| [0002](0002-engine-postgresql.md) | D2 Engine: PostgreSQL 18 in Docker | Accepted (confirmed 2026-12-18) | 2026-12-16 |
| [0003](0003-models-claude-first.md) | D3 Models: Claude now, Ollama comparison later | Accepted | 2026-12-16 |
| [0004](0004-orchestration-plain-python.md) | D4 Orchestration: plain Python + Pydantic | Accepted (confirmed 2026-12-18) | 2026-12-16 |
| [0005](0005-own-eval-harness.md) | D5 Evals: our own small harness | Accepted, Bishow to confirm | 2026-12-22 |
| [0006](0006-simulated-user.md) | D6 Simulated user: a small model, checked by a rule | Accepted, Bishow to confirm | 2026-12-22 |
| [0007](0007-ask-only-when-readings-disagree.md) | D7 Policy: ask only when the readings disagree | Accepted, Bishow to confirm | 2026-12-22 |
| [0008](0008-replay-demo.md) | D8 Showcase: public replay page + local live command | Accepted, Bishow to confirm | 2026-12-22 |

0005-0008 were decided by the project session on the day Bishow delegated delivery to it. Each still needs his own reason.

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
