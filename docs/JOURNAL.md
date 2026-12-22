# Journal

One entry per working session: what we did, what broke, what we learned. Newest first.

---

## 2026-12-17/18: home PC, first real fresh clone

**What we did**

- Identity check: `bishowlamichhane` / personal email, as CLAUDE.md §3 requires.
- Bishow cloned the repo from GitHub on his home PC and ran the documented setup. Result: Olist downloaded,
  checksums matched, all 9 tables loaded with the expected row counts, read-only role created, then
  **22 passed in 6.68 s** (Python 3.12.16, installed by uv). This is the first real fresh clone; until now the
  check had only been simulated.
- No Smart App Control problem on this PC: the venv on `D:` works, so the `C:` venv workaround stays a
  first-PC note only.
- Checked that the two "orders in November 2017" queries in `STATUS.md` run as written in PowerShell: 7,544 by
  purchase date, 4,670 by delivery date (same as on 16 Dec).

**What broke, and the fix**

1. **`docker compose up` failed: "line 1: key cannot contain a space".** `.env` had been made by copying the
   file's text from the GitHub web page, not with `cp`. GitHub's page header ("Dec 16 at 4:45 PM") became
   line 1 and every blank line was doubled. Fix: `cp .env.example .env`. Its values were identical to the
   template, so nothing was lost.
2. **`uv: command not found`.** uv, a listed prerequisite, wasn't installed. Installed with the official
   Windows command (docs.astral.sh/uv), then Cursor was restarted so its terminals saw the new PATH.
3. **uv warned "Failed to hardlink files; falling back to full copy".** Harmless: uv's cache is on `C:` and the
   project on `D:`, and hard links can't cross drives. It copies instead (installed 28 packages in 1.6 s).

**What we learned**

- Make `.env` with `cp`, never by copying from a web page: the page adds text that isn't in the file.
- After installing a command-line tool on Windows, restart the editor: its terminals keep the old PATH.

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
- Went through D1, D2 and D4 in detail. Bishow confirms each with his own reason next. Notes:
  - *Olist*: a Brazilian marketplace company that published 100,000 real orders (2016–2018) on Kaggle. Each
    order has 5 dates, so "orders in November 2017" is 7,544 by purchase date or 4,670 by delivery date (both
    verified in Postgres today). Practice datasets like Chinook don't have this kind of ambiguity naturally.
  - *Postgres in Docker*: a real database program, run in a sealed container so one command sets it up
    anywhere. It lets us create a login that can only read, so SQL written by the AI can't change anything.
  - *Plain Python + Pydantic*: Pydantic checks that the AI's structured answer has the shape we declared
    (`is_ambiguous: bool`, ...). "Plain Python" means writing each step as our own function rather than using
    LangChain or LangGraph: more code, but every line can be explained.
- Bishow is moving to his home PC. CLAUDE.md §13 now records where we stopped and the home-PC setup.

**Next:** on the home PC, Bishow runs the two queries and confirms or changes D1, D2 and D4 with his own reasons, then
answers the 3 M0 questions. Then M0 goes to the mentor. M1 after that.

## 2026-12-22: from no AI code to a measured engine

**What we did**

- Bishow delegated delivery and set the goal: publish on LinkedIn. Claude Opus 5.6 became the default model.
- Built the SQL guard, the safe executor, the model client (disk cache, spend ledger, hard cap), the baseline and the
  engine. Then 120 questions with gold SQL, a scorer, a simulated user, a runner and a report tool.
- Ran both systems on dev, twice. Results are in STATUS.md. Total API spend that day up to here: about $1.37.

**What broke**

1. The scorer's own check (`oracle` must get 100%) failed at 96%. Postgres had run out of shared memory and we scored
   that as a wrong answer (issue 0001).
2. Clear questions scored 74-78% because the gold SQL ignored a rule we had given the models (issue 0002).
3. The engine didn't ask about "orders in November 2017", the example this project is built on (issue 0003, open). That
   is also a test item, so its outcome was seen early. Noted in the issue.
4. Windows cleared the temp folder in the middle of the work. No project files were lost, but the script that first
   generated the test set was. The `.jsonl` file is now the only source.

**What we learned**

- Check the scorer with a system that must be right and one that must be wrong before paying for a real run.
- On ambiguous questions the baseline scored exactly the ceiling for a system that never asks (46.9%). Its SQL is fine. The
  missing piece is information only the user has.

**Later the same day**

- Bishow committed and pushed `f0bb73f`, accepted all 48 ambiguous labels, and approved trying the prompt change from
  issue 0003.
- The change caught 2 more ambiguous questions but asked 4 more needless ones (1 to 5 of 27), above the 10% limit written
  in ADR 0007 before the run. Keeping it or not is Bishow's call. API spend so far: $1.79.
- The changed prompt was undone. The final test ran once per system on the committed code: 43.8% to 82.6% on ambiguous
  questions averaged over every meaning, 17 to 23 of 24 when the person means the most common one.
- Built the replay page, the README chart, a 40-second video and the case study. The page's first version had layout faults
  that only showed in screenshots, so pages get looked at, not just tested. API spend so far: $2.42.
- Bishow asked for a redesign: light, one page, a story a shop owner follows, SQL visible. Rebuilt the page, the README
  chart, the video, and added a link-preview image. No API calls; every number still comes from the two test runs.
- Found while checking: the recorder's caption box shared an id with a paragraph on the new page, so the video had no
  captions. Only the frames showed it. The page also needed the two readings behind "Which city spends the most with us?",
  which the run file doesn't store. They were taken from the saved model reply, run again, and saved next to the run.
- Bishow turned that version down: "freight" means little to a recruiter, the first screen looked generated, and the
  difference between the two versions wasn't clear. Second version: opens with the delivery-time question (12.56 or 9.33
  days, drawn to scale), stacks the two versions with a verdict on each, and explains trade words where they appear in the
  recorded text.
- Bishow turned the delivery-time opening down as well: 12.56 days makes the shop look slow, and two sentences were hard to
  read. Third version: opens with products sold in 2017 (50,864 items or 17,273 different products), drawn as things you can
  count. The versions are now called "without asking" and "asking first", and dollar amounts became a ratio. What we learned:
  the first example has to need no explaining, and its numbers mustn't raise a question of their own.
- Bishow asked for a voiceover. Nine short lines made with Fish Audio's own "Miles" voice (free plan, personal use), one
  clip per scene, so each scene lasts as long as its line. Checked by transcribing every clip and by measuring that speech
  starts within about 0.1 s of its caption. The captions are the spoken words, because most feeds play videos muted.
