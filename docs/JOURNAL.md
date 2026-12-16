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

**Next:** Bishow writes his 3 ADR reasons, answers the M0 questions in `docs/LEARNING.md`, and makes the first
commit. Then M1 starts with 10 ambiguous questions written by hand.
