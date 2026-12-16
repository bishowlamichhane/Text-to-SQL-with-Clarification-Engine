# STATUS

_Updated 2026-12-16 by the project session. Rules: CLAUDE.md §11._

## Current milestone

**M0: Foundations.** Code, database and ADRs are done and tested. Waiting on Bishow: his reasons in 3 ADRs,
his answers to the M0 questions, and the first commit.

## Done since last review (Review 0)

- **D1–D4 decided by Bishow**, after options with verified facts: Olist, PostgreSQL 18 in Docker, Claude now
  (Ollama later), plain Python + Pydantic. ADRs in [docs/decisions/](docs/decisions/README.md).
- **Olist profiled before deciding.** Real, measured ambiguity: "orders in Nov 2017" is 7,544 by purchase date
  vs 4,670 by delivery date ([output](docs/research/2026-12-16-olist-profile.txt)).
- **Repo skeleton:** `pyproject.toml` (uv, Python 3.12), `src/t2s/`, `tests/`, `.gitignore`,
  `.gitattributes`, `.env.example`, MIT `LICENSE`, `README.md` with setup.
- **Database:** Postgres 18 in Docker on `127.0.0.1:55432`. The loader downloads Olist (no Kaggle account),
  pins all 9 CSVs by SHA-256, loads them in one transaction, checks every row count, and creates the
  SELECT-only role `t2s_reader` (read-only sessions, 5 s statement timeout, no temp tables).
- **22 tests pass in about 6 s:** 9 row counts, read-only default, 9 kinds of write blocked even after the
  session turns read-only mode off, statement timeout, 2 unit tests. Checked that the tests can fail: with
  `INSERT` granted, the insert test failed; after revoking, it passed (the stray row was removed).
- **Gate check run:** simulated fresh clone (the files git would commit; there are no commits yet) in Git Bash
  → the 3 documented commands → loaded in 41 s → 22 passed. Re-run in PowerShell from the repo: skips the
  download, reloads in 19.5 s, 22 passed.
- `data/README.md`: source, licence, attribution, pinned hashes, known quirks.
- CLAUDE.md §13 added at Bishow's request: Claude + Ollama comparison later, from his home PC.

## Latest eval

None yet: the eval set is M1.

## How to run on Bishow's PC

Smart App Control is on and blocks unsigned files in a venv on `D:` (details in
[docs/JOURNAL.md](docs/JOURNAL.md)). Bishow keeps the project on `D:` (decided 2026-12-16); only the venv lives
on `C:`. Cursor terminals set this automatically through `.vscode/settings.json` (local, gitignored). Check with
`echo $env:UV_PROJECT_ENVIRONMENT`; if it prints nothing, run the first line below by hand.

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\text-to-sql"
docker compose up -d --wait
uv run python -m t2s.db.load_olist     # only needed once, or after `docker compose down -v`
uv run python -m pytest
```

## Open questions for Bishow

1. **Your reasons, in your own words**, for D1 (ADR 0001), D2 (ADR 0002) and D4 (ADR 0004): one or two
   sentences each. D3 already has yours.
2. **Code licence:** I used MIT. Keep it, or do you want another?
3. ~~Smart App Control: move the repo to `C:`?~~ **Settled 2026-12-16:** the project stays on `D:`; the venv
   lives on `C:`, set automatically in Cursor terminals.
4. **Before M2:** which model per stage (my recommendation: Opus 5.5 for SQL generation), and a budget per dev
   eval run.
5. **Next step, M1 (mentor's advice):** write 10 ambiguous questions about Olist by hand, before I draft
   anything. Also pick the "as-of" date that relative questions ("last month") are measured from, since the
   data ends in October 2018.

## Open questions for the mentor

1. The fresh-clone check was a simulated clone (no commits exist yet). Please re-run it on a real clone after
   Bishow's first commit.
2. Bishow's PC has Smart App Control on, which blocks a venv on a non-system drive. On `C:` the 3 commands
   work unchanged (verified); on `D:` they need one extra environment variable, documented in the README. Is
   that acceptable for the Windows half of the M0 gate?
3. ADR 0001 defers the outside benchmark (AmbiQT / AMBROSIA) to M4. AMBROSIA's licence is unclear: the paper
   says CC BY 4.0, the site says "All rights reserved". Agree with deferring?

## Responses to mentor review

### Review 0 (16 Dec 2026)

- **Must-fix 0, no git writes:** done. No commit, push or tag; the work is listed under "Ready to commit".
- **Must-fix 1, identity:** checked at the session start; name and email match CLAUDE.md §3.
- **Must-fix 2, D1–D4 with Bishow:** done. For each: facts verified (licences, prices, hardware, library
  APIs; links in each ADR), 3 options with trade-offs and a recommendation, then Bishow chose. 4 ADRs. His
  reason for D3 is recorded word for word; for D1, D2 and D4 it is marked pending, not written for him. No
  code depends on anything undecided.
- **Must-fix 3, STATUS.md and docs/JOURNAL.md:** created.
- **Should-fix, real ambiguity in the dataset:** followed. Olist was profiled first; the numbers are in ADR 0001.
- **Should-fix, start the eval set early:** not started. Proposed as Bishow's next step (open question 5).
- **Should-fix, keep M0 small:** no LLM calls, and no `anthropic` dependency yet.

## Ready to commit

All files below are untracked. `.env` and `data/raw/` are gitignored and must stay out (checked with
`git check-ignore`). Fill the 3 pending reasons first; then check `git diff --cached` for keys (none expected).

```
.env.example  .gitattributes  .gitignore  .python-version  CLAUDE.md  LICENSE  MENTOR.md  README.md
STATUS.md  docker-compose.yml  pyproject.toml  uv.lock
data/README.md
docs/JOURNAL.md  docs/INTERVIEW.md  docs/LEARNING.md
docs/decisions/README.md  docs/decisions/0001-dataset-olist.md  docs/decisions/0002-engine-postgresql.md
docs/decisions/0003-models-claude-first.md  docs/decisions/0004-orchestration-plain-python.md
docs/research/2026-12-16-olist-profile.txt  scripts/research/profile_olist.py
src/t2s/__init__.py  src/t2s/config.py  src/t2s/db/__init__.py  src/t2s/db/connect.py
src/t2s/db/load_olist.py  src/t2s/db/schema.sql
tests/test_database.py  tests/test_schema_files.py
```

Suggested message:

```
M0: Olist in Postgres with a read-only role; decisions D1-D4

The project needs real ambiguity and a database that refuses writes on its
own before any LLM code exists. Olist gives the first: "orders in Nov 2017"
is 7,544 by purchase date and 4,670 by delivery date. Postgres gives the
second: a SELECT-only role, tested against 9 kinds of write.

- ADRs 0001-0004: dataset, engine, models, orchestration
- Loader pins all 9 CSVs by SHA-256 and loads them in one transaction
- 22 tests: row counts, read-only role, statement timeout
- data/README.md: source, CC BY-NC-SA 4.0 licence, attribution, quirks

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

No tag at M0 (the first tag, `v0-baseline`, comes with M2).

## Ready for mentor review: no

Still needed for M0: (1) Bishow's reasons in ADRs 0001, 0002 and 0004; (2) his answers to the 3 questions in
[docs/LEARNING.md](docs/LEARNING.md); (3) his first commit under the personal identity. Then this flips to yes.
