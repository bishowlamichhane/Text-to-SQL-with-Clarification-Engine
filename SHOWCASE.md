# SHOWCASE

For the mentor and the portfolio site. Every number links to the run it comes from.

**Summary.** A text-to-SQL engine that asks one clarifying question when a question has several right answers, and stays
quiet when it doesn't. Measured with and without asking on 60 held-back questions about real e-commerce data.

## Headline numbers (test split, 22 December 2026, commit `f0bb73f`)

| | Without asking | Asking first |
| --- | --- | --- |
| Ambiguous, averaged over every meaning | [43.8%](evals/results/20261222T153421-baseline-test.json) | [82.6%](evals/results/20261222T153447-engine-test.json) |
| Ambiguous, most common meaning | [17 of 24](evals/results/20261222T153421-baseline-test.json) | [23 of 24](evals/results/20261222T153447-engine-test.json) |
| Clear | [27 of 27](evals/results/20261222T153421-baseline-test.json) | [27 of 27](evals/results/20261222T153447-engine-test.json) |
| Needless questions on clear items | 0 of 27 | [1 of 27](evals/results/20261222T153447-engine-test.json) |
| Cost per question | [$0.0038](evals/results/20261222T153421-baseline-test.json) | [$0.0065](evals/results/20261222T153447-engine-test.json) |
| First reply, p50 / p95 | [1.7 s / 3.1 s](evals/results/20261222T153421-baseline-test.json) | [2.2 s / 5.8 s](evals/results/20261222T153447-engine-test.json) |

Always say next to the headline: 24 ambiguous questions, written by the model being tested and reviewed by one person; 43.8%
is the most a system that never asks can score on that measure.

Reproduce: `uv run python -m t2s.evals.run --system baseline --split test`, then `--system engine`.

## Decisions

[Ask only when the answers differ](docs/decisions/0007-ask-only-when-readings-disagree.md) ·
[score every meaning](docs/decisions/0006-simulated-user.md) ·
[plain Python, no framework](docs/decisions/0004-orchestration-plain-python.md)

## Issues and fixes

[Database failure scored as a wrong answer](docs/issues/0001-shared-memory-scored-as-wrong-answers.md) ·
[answer key broke our own rule](docs/issues/0002-gold-sql-broke-our-own-convention.md) ·
[a prompt change we measured and dropped](docs/issues/0003-engine-settles-the-usual-reading-itself.md)

## Links and media

- Replay page: https://bishowlamichhane.github.io/Text-to-SQL-with-Clarification-Engine/
- Video: [docs/media/demo.mp4](docs/media/demo.mp4) · GIF: [docs/media/demo.gif](docs/media/demo.gif) ·
  Chart: [docs/results.svg](docs/results.svg) · Link preview: [docs/media/preview.png](docs/media/preview.png)

## Tools used

| Tool | Used for |
| --- | --- |
| PostgreSQL 18 in Docker | The data, and a login that can only read |
| Claude Opus 5.6 / Claude Haiku 5.5 | Writing the readings and SQL / playing the person in the evals |
| Pydantic | Checking the shape of every model reply |
| sqlglot | Checking the SQL before it runs |
| pytest, ruff, uv | Tests, linting, pinned installs |
| Fish Audio | The voice in the video. It is an AI voice ("Miles"), not a recording of a person |

"What each taught me" is for Bishow to add in his own words.
