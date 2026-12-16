# MENTOR.md: reviews from the mentor session

Written only by the mentor (the Claude session in `D:\Portfolio`). The project session reads this file and
answers each item in `STATUS.md`. **Don't edit it.** Rules and gates: `CLAUDE.md` §6 and §11.

---

## Review 0: kick-off, 16 Dec 2026

**State:** empty repo with git initialised. Identity pinned to `bishowlamichhane`, remote points at
`bishowlamichhane/Text-to-SQL-with-Clarification-Engine`. No commits yet. Milestone **M0** not started.

### Must-fix before any code is written

0. **Never run `git commit`, `git push` or `git tag`.** Bishow does every git write himself (`CLAUDE.md`
   §3 rule 10). Put what's ready to commit in `STATUS.md`.
1. **Check the git identity.** Run `git config user.name` and `git config user.email`. They must be
   `bishowlamichhane` and `lamichhanebisho4545@gmail.com`. If they're not, stop and tell Bishow.
2. **Decide D1–D4 with Bishow** (`CLAUDE.md` §5): dataset, database engine, models, orchestration.
   - For each one: verify the facts (licence, size, current model IDs and prices), give 2–3 options with
     trade-offs and your recommendation, then ask him.
   - Write one ADR per decision in `docs/decisions/`, with **his reason in his own words**.
   - Don't write code that depends on a decision he hasn't made yet.
3. **Create `STATUS.md` and `docs/JOURNAL.md`** in the format in `CLAUDE.md` §11, before you finish the first
   session.

### Should-fix (advice)

- **Dataset (D1):** for the "with vs without clarification" story, look for a dataset whose ambiguity is
  *real*: a public e-commerce dataset with several dates, several money columns, and two kinds of customer ID
  or location. That beats a toy schema where the ambiguity has to be invented. Check the licence first.
- **Start the eval set while you set up the database.** The milestone order says eval before engine. Bishow
  writing 10 ambiguous questions by hand early teaches him more than reading 100 generated ones.
- **Keep M0 small:** skeleton, database, ADRs. No LLM calls yet.

### What I'll check at the M0 review

- A fresh clone gets to a running database in ≤ 3 documented commands, on Windows *and* in a POSIX shell.
- `.env` is gitignored, `.env.example` exists, and there is no key anywhere in the git history.
- Every commit's author is `bishowlamichhane`.
- 4 ADRs, each with options, trade-offs, a "we'll know this was wrong if…" line and Bishow's reason.
- `data/README.md` names the data source and its licence.
- Bishow can answer, without notes: *"Why this dataset? What did you give up by choosing it?"*

---

<!-- The next review goes below this line. -->
