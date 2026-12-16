# STATUS

_Updated 2026-12-16 by the project session. Rules: CLAUDE.md §11._

## Current milestone

**M0: Foundations.** Code, database and ADRs are done, tested, committed and pushed (`d0a4e9d`). Not closed:
D1, D2 and D4 are **provisional** (Bishow picked them before they were explained; teaching is under way), and
the 3 M0 questions are unanswered. **Bishow continues on his home PC from 17 Dec:** setup and next steps are
in CLAUDE.md §13.

## Done since last review (Review 0)

- **D1–D4:** options with verified facts, then Bishow chose Olist, PostgreSQL 18 in Docker, Claude now (Ollama
  later), plain Python + Pydantic. D3 is his own call in his own words. D1, D2 and D4 are provisional: he said
  afterwards he didn't know what Olist or Pydantic was, so he'll confirm or change them once taught. ADRs in
  [docs/decisions/](docs/decisions/README.md).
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

## How to run

**Home PC (from 17 Dec):** CLAUDE.md §13.2 (clone, set the repo identity, then the 3 setup commands).

**First PC:** Smart App Control is on and blocks unsigned files in a venv on `D:` (details in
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

1. **Teaching tasks, open since 16 Dec:**
   (a) Run the two "orders in Nov 2017" queries yourself, in PowerShell, with the database running. Expect
   **7544** and **4670**: same question, two correct-looking answers.
   ```powershell
   docker compose exec db psql -U postgres -d t2s -c "SELECT count(*) FROM olist.orders WHERE order_purchase_timestamp >= '2017-11-01' AND order_purchase_timestamp < '2017-12-01';"
   docker compose exec db psql -U postgres -d t2s -c "SELECT count(*) FROM olist.orders WHERE order_delivered_customer_date >= '2017-11-01' AND order_delivered_customer_date < '2017-12-01';"
   ```
   (b) Now that D1, D2 and D4 have been explained (summary in `docs/JOURNAL.md`, 16 Dec), confirm or change
   each one, with one sentence on why, in your own words. D3 already has yours.
2. **Code licence:** I used MIT. Keep it, or do you want another?
3. ~~Smart App Control: move the repo to `C:`?~~ **Settled 2026-12-16:** the project stays on `D:`; the venv
   lives on `C:`, set automatically in Cursor terminals.
4. **Before M2:** which model per stage (my recommendation: Opus 5.5 for SQL generation), and a budget per dev
   eval run.
5. **Next step, M1 (mentor's advice):** write 10 ambiguous questions about Olist by hand, before I draft
   anything. Also pick the "as-of" date that relative questions ("last month") are measured from, since the
   data ends in October 2018.

## Open questions for the mentor

1. My fresh-clone check was simulated (there were no commits then). The first commit, `d0a4e9d`, is now on
   GitHub, and Bishow's home-PC setup on 17 Dec will be the first real fresh clone; the result goes in the
   journal. Please re-run it yourself too.
2. Bishow's PC has Smart App Control on, which blocks a venv on a non-system drive. On `C:` the 3 commands
   work unchanged (verified); on `D:` they need one extra environment variable, documented in the README. Is
   that acceptable for the Windows half of the M0 gate?
3. ADR 0001 defers the outside benchmark (AmbiQT / AMBROSIA) to M4. AMBROSIA's licence is unclear: the paper
   says CC BY 4.0, the site says "All rights reserved". Agree with deferring?

## Responses to mentor review

### Review 0 (16 Dec 2026)

- **Must-fix 0, no git writes:** done. The project session made no commit, push or tag. Bishow committed and
  pushed `d0a4e9d` himself, under the personal identity (checked: no `.env`, no data, no keys in it).
- **Must-fix 1, identity:** checked at the session start; name and email match CLAUDE.md §3.
- **Must-fix 2, D1–D4 with Bishow:** partly done. For each: facts verified (licences, prices, hardware,
  library APIs; links in each ADR), 3 options with trade-offs and a recommendation, then Bishow chose. 4 ADRs.
  D3 is his own call, recorded word for word. **D1, D2 and D4 are provisional:** asked for his reasons, he said
  he didn't know what Olist or Pydantic was, so the choice wasn't yet his own. That was my mistake (I asked
  before teaching). Teaching has started; he will confirm or change each one with his own reason.
- **Must-fix 3, STATUS.md and docs/JOURNAL.md:** created.
- **Should-fix, real ambiguity in the dataset:** followed. Olist was profiled first; the numbers are in ADR 0001.
- **Should-fix, start the eval set early:** not started. Proposed as Bishow's next step (open question 5).
- **Should-fix, keep M0 small:** no LLM calls, and no `anthropic` dependency yet.

## Ready to commit

The first commit (`d0a4e9d`) is pushed. This one hands the project over to the home PC. Files changed:

```
CLAUDE.md  STATUS.md  docs/JOURNAL.md
docs/decisions/README.md  docs/decisions/0001-dataset-olist.md
docs/decisions/0002-engine-postgresql.md  docs/decisions/0004-orchestration-plain-python.md
```

Suggested message: `Hand-over to home PC: record where M0 stopped; mark D1, D2, D4 provisional`, with the body:
"I picked D1, D2 and D4 before they were explained to me, so they stay provisional until I confirm them in my
own words. CLAUDE.md section 13 tells the next session where we stopped, how to set up the home PC and how to
teach."

No tag at M0 (the first tag, `v0-baseline`, comes with M2).

## Ready for mentor review: no

Still needed for M0: (1) Bishow confirms or changes D1, D2 and D4, with his own reasons in ADRs 0001, 0002 and
0004; (2) he answers the 3 questions in [docs/LEARNING.md](docs/LEARNING.md) after being taught those parts;
(3) a real fresh clone on the home PC works with the documented commands. Then this flips to yes.
