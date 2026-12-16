# Journal

One entry per working session: what we did, what broke, what we learned. Newest first.

---

## 2026-12-16: kick-off, decisions D1–D4, M0 database

**What we did**

- Checked the git identity (personal; matches CLAUDE.md §3). Read CLAUDE.md and MENTOR.md (Review 0).
- Verified the facts behind D1–D4: Olist's licence from Kaggle's API metadata (CC BY-NC-SA 4.0); AmbiQT
  (MIT repo) and AMBROSIA (licence conflict); Claude model IDs and prices from the live pricing page;
  structured-outputs support; Ollama's Windows GPU list against this PC's hardware; Postgres, DuckDB,
  psycopg, pydantic-settings and LangGraph docs.
- Downloaded Olist with no Kaggle account and profiled it. The ambiguity is real and large: "sales in SP" is
  R$8.75M by seller state and R$5.20M by customer state.
- Bishow chose Olist, PostgreSQL in Docker, Claude for now (Ollama later on his home PC), and plain Python +
  Pydantic. ADRs 0001–0004 written; his reasons for D1, D2 and D4 still to come.
- Checked which keys the real data satisfies before writing the schema: every primary key holds except
  `order_reviews.review_id` (814 duplicates), and every foreign key except products → category translation.
- Built the skeleton, the Postgres setup, the loader and 22 tests. Ran the 3-command setup from a simulated
  fresh clone in Git Bash: loaded in 41 s, 22 passed.

**What broke, and the fix**

1. **Windows Smart App Control blocked the virtual environment.** First uv's generated launcher
   (`t2s-load-data.exe`), then the venv's `python.exe` (an unsigned uv launcher), then compiled modules
   (`pydantic_core`, a DLL bundled with psycopg). Smart App Control is on for this PC (registry state 1). A venv
   made from the PSF-signed python.org interpreter fixed `python.exe` but not the DLLs. The same packages load
   fine from `C:` (tested with the same Python and packages), so the trigger is the venv's location on `D:`.
   Both drives are NTFS, so *why* the location matters is not established. Fix: put the venv on `C:` with
   `UV_PROJECT_ENVIRONMENT` and run everything as `python -m ...` instead of through generated `.exe` launchers.
   Documented in README. We did not touch the security setting.
2. **Each new database connection took about 2 s.** `localhost` tries IPv6 (`::1`) first, but the container
   listens on IPv4 only. Switching the default host to `127.0.0.1` took the test suite from 48 s to 6.2 s.
3. **DuckDB 2.0 removed `relation.fetchone()`.** Use `con.execute(sql).fetchone()`.
4. **The Windows console (cp1252) can't print DuckDB's table borders.** `python -X utf8` fixes it.
   `PYTHONIOENCODING` doesn't help under `-I`, which ignores environment variables.
5. **Kaggle's dataset page doesn't render for a fetcher.** Its API metadata endpoint gave the licence and the
   versions.
6. **PowerShell 5.1 `Set-Content -Encoding utf8` writes a byte-order mark.** It appeared in `.env`; stripped.
7. **A checksum I shortened by hand in `data/README.md` was wrong.** Replaced with full hashes, checked by
   script against the loader.

**What we learned**

- A read-only default and a statement timeout on a role are *session settings*: the session can turn them off.
  The real guarantee is the privileges. The tests prove it by switching read-only mode off and still failing
  9 kinds of write.
- A test that can't fail proves nothing. Granting `INSERT` for a moment made the insert test fail, as it
  should; the stray row it left was deleted afterwards.
- Pinning data by checksum matters for evals: if Kaggle changed a file, every result would shift silently.

**Later the same day**

- Bishow committed and pushed everything as `d0a4e9d` (personal identity; no `.env`, no data, no keys:
  checked).
- In Cursor's default terminal (MSYS2 bash) the PowerShell check `echo $env:...` printed nonsense. In a
  PowerShell terminal, with `.vscode/settings.json` setting `UV_PROJECT_ENVIRONMENT` for every new terminal,
  his own test run gave **22 passed in 6.94 s**. The project stays on `D:` (his decision).
- **Asked for his reasons for D1, D2 and D4, Bishow said he didn't know what Olist or Pydantic was.** He had
  picked the recommended options without understanding them: my mistake for asking before teaching. The 3
  ADRs are now marked provisional. What he was taught:
  - *Olist*: a Brazilian marketplace company that published 100,000 real orders (2016–2018) on Kaggle. Each
    order has 5 dates, so "orders in November 2017" is 7,544 by purchase date or 4,670 by delivery date (both
    verified in Postgres today). Practice datasets like Chinook don't have this kind of ambiguity naturally.
  - *Postgres in Docker*: a real database program, run in a sealed container so one command sets it up
    anywhere. It lets us create a login that can only read, so SQL written by the AI can't change anything.
  - *Plain Python + Pydantic*: Pydantic checks that the AI's structured answer has the shape we declared
    (`is_ambiguous: bool`, ...). "Plain Python" means writing each step as our own function rather than using
    LangChain or LangGraph: more code, but every line can be explained.
- Bishow is moving to his home PC. CLAUDE.md §13 now records where we stopped, the home-PC setup and how to
  teach him.

**Next:** on the home PC, finish the teaching: Bishow runs the two queries, confirms or changes D1, D2 and D4
with his own reasons, then learns and explains back the read-only role and the checksums (3 M0 questions).
Then M0 goes to the mentor. M1 after that.
