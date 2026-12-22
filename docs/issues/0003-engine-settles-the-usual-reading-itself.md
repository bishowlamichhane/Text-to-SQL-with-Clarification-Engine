# 0003. The engine sometimes settles the usual reading itself, without asking

- **Found:** 2026-12-22, error analysis of the second dev run
  ([engine](../../evals/results/20261222T143602-engine-dev.json))
- **Status:** open. The fix changes a prompt, so it waits for Bishow's OK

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

## Proposed fix (not applied)

Replace that sentence with: "If one reading is more usual but a colleague could still mean another, list both: the user
is only asked when the answers differ. If the question really has one reading, list one."

## What to watch

Unnecessary questions on clear items (now 1 of 27) and cost per question (now $0.0059) could both go up.
