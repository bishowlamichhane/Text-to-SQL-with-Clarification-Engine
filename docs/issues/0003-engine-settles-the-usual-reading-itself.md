# 0003. The engine sometimes settles the usual reading itself, without asking

- **Found:** 2026-12-22, error analysis of the second dev run
  ([engine](../../evals/results/20261222T143602-engine-dev.json))
- **Status:** closed as a known limit. The fix was tried on dev, broke our limit for needless questions, and was undone

## Symptom

On dev the engine answered 3 of 24 ambiguous questions without asking. Each time it listed only one reading:

| Item | Question | It assumed | It never mentioned |
| --- | --- | --- | --- |
| amb-003 | How many orders from customers in Rio de Janeiro state did we have in the first quarter of 2018? | placed: 2,722 | delivered: 2,380 |
| amb-008 | How many items did we ship in June 2018? | handed to the carrier: 7,008 | received: 7,887 |
| amb-022 | How many customers do we have? | people: 96,096 | customer records: 99,441 |

The live command did the same with "How many orders did we have in November 2017?" (7,544; by delivery it is 4,670).

**That question is also a test item (amb-001), so one test outcome was seen before the test run.** The fix is based on the
dev items above. This is disclosed wherever the test result is reported.

## Probable cause

The prompt says "Most questions have exactly one reading: then list one." The model reads that as permission to drop a
less usual reading. It doesn't need to: listing an extra reading costs little, because the engine only asks when the
results differ.

## Fix tried

Replace that sentence with: "If one reading is more usual but a colleague could still mean another, list both: the user
is only asked when the answers differ. If the question really has one reading, list one."

## Result (dev split)

| | [Original prompt](../../evals/results/20261222T143602-engine-dev.json) | [Changed prompt](../../evals/results/20261222T144904-engine-dev.json) |
| --- | --- | --- |
| Ambiguous, average over every reading | 93.8% (22.5/24) | 97.9% (23.5/24) |
| Asked when it should have | 21/24 | 23/24 |
| **Unnecessary questions on clear items** | **1/27 (3.7%)** | **5/27 (18.5%)** |
| Cost per question | $0.0059 | $0.0067 |
| First response, p50 | 2.1 s | 2.9 s |

- It now asks about amb-008 and amb-022, but still not about amb-003, the "orders in a period" case that started this.
- It also asks needless questions, for example "How many orders have no review?" -> "Should an order with only a star
  score count as having no review?"
- [ADR 0007](../decisions/0007-ask-only-when-readings-disagree.md) set the limit before this run: above 10% unnecessary
  questions means the policy is wrong. 18.5% breaks it, so the project session recommended going back to the original.

## Decision

Bishow left the choice to the project session ("do whatever u think is fine", 22 Dec). The original prompt was restored, and the
final test ran on it. On test the engine missed 6 of 24 ambiguous questions ([run](../../evals/results/20261222T153447-engine-test.json)), 4 of them about dates or
periods. Listed as a limit in the README.
