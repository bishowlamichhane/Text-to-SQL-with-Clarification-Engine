# 0001. A full shared-memory segment was scored as a wrong answer

- **Found:** 2026-12-22, by the `oracle` system (it answers with the gold SQL, so it must score 100%)
- **Status:** fixed, with regression tests in [tests/test_execute.py](../../tests/test_execute.py)

## Symptom

`oracle` on dev scored 96.3% on clear questions and 95.8% on ambiguous ones. Running it again alone gave 100%.
Nothing was printed; a real system would just have looked slightly worse.

## Root cause

1. Docker gives a container 64 MB of shared memory. Postgres uses it for parallel queries, and with several large
   queries at once it ran out: `could not resize shared memory segment ... No space left on device`.
2. `run_select` returned *every* database error as "this query failed", so the scorer read a broken database as a
   wrong answer.

My first guess, the 5-second statement timeout, was wrong: the slowest gold query took under 1 second at 16 parallel
queries. The Postgres log had the real cause.

## Fix

- `shm_size: 512mb` in `docker-compose.yml`.
- `run_select` raises `DatabaseUnavailableError` for server faults (SQLSTATE classes 08, 53, 57P, 58). The runner then
  saves nothing and says so.
- The runner also refuses to score an item whose gold query fails.

## Result (same load: 8 eval processes at once)

| | Before | After |
| --- | --- | --- |
| Oracle runs scoring 100% | 0 of 4 | 4 of 4 |
| Shared-memory errors in the Postgres log | 37 | 0 |
