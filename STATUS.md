# STATUS

_Updated 2026-12-22 by the project session. Rules: CLAUDE.md §11._

## Current milestone

**First public version, ending in a LinkedIn post.** On 22 Dec Bishow delegated delivery to the project session. The
order changed: M1, M2 and M4 first, then the demo and the post. M3 (schema RAG) and most of M5 come after the post,
because the 9-table schema fits in the prompt.

## Roadmap

| Checkpoint | Done when | State |
| --- | --- | --- |
| CP1 Test set and scorer | 120 questions, every gold query checked, oracle 100% and null 0% | **Reached** |
| CP2 Baseline | Full dev run, failures read | **Reached** |
| CP3 Clarification engine | Full dev run, failures read, issue 0003 settled | **Reached** |
| CP4 Test run | Ambiguous labels reviewed, code committed, test run once per system | **Reached** |
| CP5 Demo and case study | Replay page with a with/without switch, README, `SHOWCASE.md` | **Built**, waiting for the commit |
| CP6 Published | Pages live, LinkedIn post up | Waiting for Bishow |

## Latest eval (test split, 60 questions, commit `f0bb73f`, run once)

| | [Baseline](evals/results/20261222T153421-baseline-test.json) | [Engine](evals/results/20261222T153447-engine-test.json) |
| --- | --- | --- |
| Ambiguous, average over every reading | 43.8% (also the ceiling without asking) | **82.6%** |
| Ambiguous, most common reading | 70.8% (17/24) | **95.8%** (23/24) |
| Clear | 100% (27/27) | 100% (27/27) |
| Unanswerable, declined honestly | 100% (9/9) | 100% (9/9) |
| Asked when it should have | never asks | 75.0% (18/24) |
| Unnecessary questions on clear items | never asks | 3.7% (1/27) |
| First response, p50 / p95 | 1.7 s / 3.1 s | 2.2 s / 5.8 s |
| Cost per question / per correct answer | $0.0038 / $0.0049 | $0.0065 / $0.0070 |

- Gain on the first row: 38.9 points, 95% bootstrap interval 28.5 to 47.9 (24 questions). No question got worse.
- Lower than on dev (46.9% to 93.8%), which is what a held-back split is for.
- One test outcome (amb-001) was seen before this run, see issue 0003.

## Issues

- [0001](docs/issues/0001-shared-memory-scored-as-wrong-answers.md) fixed: a full shared-memory segment was scored as a
  wrong answer.
- [0002](docs/issues/0002-gold-sql-broke-our-own-convention.md) fixed: the gold SQL broke a rule we gave the models.
- [0003](docs/issues/0003-engine-settles-the-usual-reading-itself.md) closed as a known limit: the engine sometimes settles
  the usual reading itself. The prompt fix caused too many needless questions and was undone.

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

1. **The 3 M0 questions** in `docs/LEARNING.md` are still unanswered.
2. **ADRs 0005-0008** need your own reasons before the mentor's review.
3. **Code licence:** MIT for now. Keep it?

## Open questions for the mentor

1. My first fresh-clone check was simulated (there were no commits then). **Done for real on 2026-12-18:**
   Bishow cloned from GitHub on his home PC and the documented setup gave 22 passed (journal, 17/18 Dec). The
   two snags were his `.env` being pasted from the web page and uv not yet installed, not the code. Please
   re-run it yourself too.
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
- **Must-fix 2, D1–D4 with Bishow:** done 2026-12-18. For each: facts verified (licences, prices, hardware,
  library APIs; links in each ADR), 3 options with trade-offs and a recommendation, then Bishow chose. 4 ADRs.
  D3 is his own call, recorded word for word. D1, D2 and D4 were provisional at first, because I asked before teaching.
  He confirmed all three with his own reasons on 2026-12-18.
- **Must-fix 3, STATUS.md and docs/JOURNAL.md:** created.
- **Should-fix, real ambiguity in the dataset:** followed. Olist was profiled first; the numbers are in ADR 0001.
- **Should-fix, start the eval set early:** done 2026-12-22, 120 items, before any engine result existed.
- **Should-fix, keep M0 small:** no LLM calls, and no `anthropic` dependency yet.

## Ready to commit

Everything in `git status` (checked: no `.env`, no key, no data files). Suggested message:
`Add the final test results, the replay page and the case study`.

Suggested tag on `f0bb73f`: `v2-clarify` (it holds the code both test runs used, baseline included).

## Ready for mentor review: no

Waiting for: Bishow's 3 M0 answers and his reasons for ADRs 0005-0008.
