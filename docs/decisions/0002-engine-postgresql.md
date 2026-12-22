# 0002. Database engine: PostgreSQL 18 in Docker (D2)

- **Status:** Accepted. Chosen 2026-12-16 before it had been explained; confirmed by Bishow on 2026-12-18
  after being taught it
- **Date:** 2026-12-16 (confirmed 2026-12-18)
- **Decided by:** Bishow

## Context

The pipeline will run SQL that a model wrote. "Production-level AI" (CLAUDE.md §1) means that SQL must not be
able to change data or run forever, and the setup must still be easy for a reviewer: fresh clone to running
database in 3 documented commands or fewer, on Windows and in a POSIX shell. Docker Desktop is already
installed on Bishow's machine.

## Options considered

1. **PostgreSQL in Docker.** Users, roles and privileges; `default_transaction_read_only`; `statement_timeout`
   ("Abort any statement that takes more than the specified amount of time",
   [docs](https://www.postgresql.org/docs/current/runtime-config-client.html)). The dialect most text-to-SQL
   work targets. Needs Docker.
2. **DuckDB file.** `pip install` and nothing else; `duckdb.connect(..., read_only=True)`
   ([docs](https://duckdb.org/docs/2.0/clients/python/dbapi.html)); fast on analytics. No users or roles, and
   its Python API docs list no per-statement timeout setting (only `con.abort()`), so we would build our own.
3. **SQLite.** Python standard library, zero setup. Dates are stored as text (no timestamp type), a poor fit
   when date ambiguity is a core topic; no roles and no statement timeout.

## Decision

PostgreSQL 18 (`postgres:18` image) via Docker Compose, listening on `127.0.0.1:55432` only. Two accounts:

- `postgres` (admin) owns the tables; only the data loader uses it.
- `t2s_reader` runs every generated query: `SELECT` on the `olist` tables and nothing else; sessions default to
  read-only, a 5 s statement timeout, and `search_path = olist`; no temporary tables.

## Bishow's reason (his words)

> Docker is fine with Postgres for now, as I have experience in Postgres and Docker, and have used a VPS to
> run dockerized containers on hosted platforms. I haven't used SQLite or DuckDB. I think containerizing
> images with Docker is good practice, as it means my code will run on anyone's PC without version issues.
> And Postgres is scalable.

_(2026-12-18, spelling corrected only.)_

**Session notes, given to Bishow on 2026-12-18:**

- Today Docker pins the *database* (the `postgres:18` image). The Python side is pinned by `uv.lock`, which is
  why every machine installs the same 28 package versions. The app itself goes into Docker at M5.
- Scale isn't what this project needs: Olist is about 1.5 million rows. The project-specific reason for
  Postgres is safety: a login that can only read and a per-query time limit, both proven by the tests.
- His VPS experience lowers the "hosted Postgres for the demo" cost below. It's relevant to D8 at M5.

## Trade-offs accepted

- **Docker is a prerequisite** for reviewers, and CI (M5) needs a Postgres service container.
- **A live demo needs a hosted Postgres** (decided with D8 at M5), not just a file next to the app.
- **Load time:** a full load takes about 20 s with the CSVs already downloaded and 41 s including the download
  (measured 2026-12-16 on Bishow's machine), against roughly nothing for a prebuilt DuckDB file.
- **Port 55432, not the default 5432**, because 5432 was already taken on Bishow's machine. Configurable in
  `.env`.
- **What the database does *not* guarantee:** the read-only default and the timeout are session settings, so
  a query batch could switch them off (`SET statement_timeout = 0`, `set_config(...)`). The hard guarantee is
  the privileges: the tests switch read-only mode off and show 9 kinds of write still fail
  (`tests/test_database.py`). In M5 the executor will also set the limits on every transaction, and the SQL
  validator will allow one `SELECT` only, with no `SET` and no `set_config`.

## We'll know this was wrong if…

- The mentor's fresh-clone check, or a reviewer, can't get the database running with the documented commands.
- Hosting Postgres for the demo (M5/M6) costs more time or money than the production story is worth.
- The execution stage dominates p95 latency at M2, where a file-based engine would not.

## Sources

- PostgreSQL 19 docs, client connection defaults (checked 2026-12-16):
  <https://www.postgresql.org/docs/current/runtime-config-client.html>
- DuckDB Python DB-API docs: <https://duckdb.org/docs/2.0/clients/python/dbapi.html>
- `postgres:18` image inspected locally: `PGDATA=/var/lib/postgresql/18/docker`, volume `/var/lib/postgresql`.
