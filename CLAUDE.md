# CLAUDE.md: Text-to-SQL with a Clarification Engine

Project 1 of 5 in Bishow Lamichhane's AI-engineering portfolio. Written 16 Dec 2026 by the **mentor** session
(see §0). Read this whole file at the start of every session, then `MENTOR.md`, then `STATUS.md`.

---

## 0. Who is who

- **Bishow** owns the project. He is an AI engineer who has shipped two production AI shopping assistants
  (Claude agents with tools, MCP, output guardrails, LangSmith evals, prompt caching). **He makes the
  decisions, and he must be able to explain every decision, number and module here in an interview.**
- **You** (the Claude session in this repo) build it with him and teach him as you go (§9).
- **The mentor** is the Claude session in `D:\Portfolio`, which builds Bishow's portfolio site. It wrote this
  file, reviews every milestone, clones and runs the repo, re-runs the evals, and writes `MENTOR.md`. It will
  reject work that breaks §3 or the gate criteria in §6.

**Start of every session:**
1. Read `CLAUDE.md`, `MENTOR.md` (open **must-fix** items come before anything else), then `STATUS.md`.
2. Tell Bishow in 3 lines where things stand and what you propose to do next.

**End of every session** (or when Bishow says stop): update `STATUS.md` and add a `docs/JOURNAL.md` entry.
Never leave the logs behind the code.

---

## 1. What this project must prove

There are thousands of text-to-SQL demos, so another one that works proves nothing. A hiring manager wants
proof that the person who built it:

1. **Found a real problem.** An ambiguous question ("revenue last month by region") produces SQL that runs and
   returns a confident number that may be the wrong one. No error, no warning.
2. **Measured it**, with and without the clarification engine, on an evaluation set he designed.
3. **Made deliberate decisions** and can name what each one costs.
4. **Hit real issues and fixed them at the root**, with a regression test so they stay fixed.
5. **Built it like production AI**: evaluated, fast enough, cheap enough, safe and observable.

Everything you build must feed one of these two lenses (they come from the brief Bishow is following).

### Lens A: the five pillars

| Pillar | What it must look like in this repo |
| --- | --- |
| **Evaluation** | A labelled eval set (dev + frozen test), one command to run it, results saved per version, error analysis after every run |
| **RAG** | Schema retrieval: tables, columns, a business glossary, sample values and worked examples, chosen per question. Retrieval **recall@k** measured against gold tables/columns |
| **Latency** | p50 / p95 per stage and end to end; time to the first useful output (an answer or a clarifying question) |
| **Cost** | Tokens and $ per query, per stage; **$ per correct answer**; what caching and model routing saved |
| **Production-level AI** | Read-only execution, SQL validation, timeouts, row limits, bounded retries, tracing, tests, CI, Docker, a deployable demo |

### Lens B: the engineering story (logged as it happens, never reconstructed at the end)

| Element | Where it lives | Format |
| --- | --- | --- |
| **Decisions** | `docs/decisions/NNNN-title.md` | Context → options considered → decision → **trade-offs accepted** → "we'll know this was wrong if…" → decided by |
| **Trade-offs** | inside each decision, and in the README | What we gave up, in numbers where possible |
| **Issues** | `docs/issues/NNNN-title.md` | Symptom → how it was found (which eval case or run) → root cause → fix → result (**before/after numbers**) → regression test added |
| **Fixes** | same file as the issue | Link to the commit and the eval run that proves it |

### The headline

One before/after result the whole project builds towards. For example: *"Execution accuracy on ambiguous
questions: X% → Y% with the clarification engine, at a cost of Z extra turns and W ms."* It must come from real
eval runs, with the downside stated next to the upside. **No number is invented, rounded up, or taken from a
hand-picked subset.**

---

## 2. The problem: ambiguity in text-to-SQL

The LLM writes valid SQL for *one* reading of the question and never says it picked one. The output looks
authoritative, so the user trusts it.

**Types of ambiguity to cover** (examples assume an e-commerce database):

| Type | Example | Readings |
| --- | --- | --- |
| Vocabulary | "revenue last month" | gross item price? price + freight? payments received? net of refunds? |
| Column / attribute | "orders by date" | purchase date? approval date? delivery date? |
| Time | "last month", "this year" | calendar month or last 30 days? which time zone? calendar or fiscal year? |
| Entity / identity | "how many customers" | distinct accounts or distinct people? |
| Aggregation / scope | "top customers", "average order value" | ranked by spend, orders or items? top 5 or 10? mean per order or per customer? |
| Value | "sales in Paris" | which Paris? is that value even in the data? |
| Join path | "products sold by sellers in SP" | seller's state or customer's state? |
| Unanswerable | "profit by category" | there is no cost column: say so, don't invent one |
| Follow-up | "and last year?" | carry the earlier resolution into the new question |

**The engine's loop:** detect ambiguity → decide whether to ask or assume → if asking, ask **one** targeted
question whose options come from the schema and the data, not from the model's imagination → resolve →
generate SQL → validate → execute → answer with the SQL and any assumption stated.

**The central trade-off.** Asking too often is annoying, and an engine that always asks scores well on
accuracy for the wrong reason. Asking too rarely leaves confident wrong answers. Measure both sides (§7). Policy
options for Bishow to weigh (none chosen yet):
- never ask (the baseline);
- ask whenever ambiguity is detected;
- **ask only when the readings disagree**: run the candidate SQLs and ask only if their results differ
  materially. This saves questions but costs extra queries and latency;
- assume the most likely reading, state the assumption, and offer the alternatives in one click.

---

## 3. Hard rules

1. **Personal project. GitHub `bishowlamichhane` only.** This repo's `.git/config` pins the identity
   `bishowlamichhane <lamichhanebisho4545@gmail.com>`. The machine's *global* git identity is a work account.
   At the start of every session, run `git config user.email`. If it isn't the personal one, stop and tell
   Bishow.
   **Never write the work account's GitHub name anywhere in this repo**: not in code, docs or messages.
   No code, data, prompts or client names from Bishow's employer.
2. **No secrets in git.** `.env` stays gitignored; commit only `.env.example`. Check `git diff --cached` for keys
   before every commit.
3. **Every number traces to a run.** Each eval run writes `evals/results/<run-id>.json` with the command, git
   commit, dataset version, split, model IDs, prompt version, date and per-item outputs. Any number in the
   README or `SHOWCASE.md` links to its result file.
4. **The test split is frozen.** Tune prompts and thresholds on **dev** only. Run **test** only at milestone
   gates. Changing a test label is an issue (`docs/issues/`) with a reason, never a silent edit.
5. **No hidden failures.** Failing cases stay in the set. Report regressions. If the clarification engine makes
   a metric worse, say so in the README: an honest trade-off is worth more than a perfect score.
6. **Bishow decides.** For any choice that shapes the project (stack, data, models, policy, metrics, showcase),
   give him 2–3 options with trade-offs and your recommendation, then ask. Log his choice **and his reason in
   his own words** in an ADR. Small implementation details are yours to decide.
7. **Code he can explain.** Small typed modules, clear names, no clever tricks. Add a framework only if an ADR
   justifies it.
8. **Licensed data only.** Record the source and licence in `data/README.md`. Label synthetic data as synthetic
   everywhere it appears.
9. **Verify before you cite.** Papers, benchmarks, model IDs, prices and library APIs: check the current source
   (official docs, the paper's page) and link it. Never cite from memory. Use the `claude-api` skill for
   Anthropic model IDs and pricing.
10. **Never commit, push, tag or rewrite history: Bishow does all git writes himself.**
    - When a piece of work is ready, say so in `STATUS.md` under "Ready to commit". List the files and give
      a suggested commit message that says *why*.
    - Then stop.
    - `git status`, `git diff` and `git log` are fine.
11. **Windows machine.** PowerShell and Git Bash are both available. Python 3.12 is installed. Keep setup
    instructions cross-platform, because reviewers may be on macOS or Linux.

---

## 4. Background the mentor collected

- **The brief Bishow follows:** the YouTube video "5 AI Engineer projects that will give you unfair advantage
  in 2026" (Akber Shaikh). Bishow watched 0:00–2:46 (Introduction, "The Rule" at 0:44, Project 1 at 1:20). The
  mentor could not get the transcript, so the principles above come from Bishow's screenshots:
  - the five pillars: Evaluation · RAG · Latency · Cost Optimization · production-level AI;
  - **Decisions · Trade-offs · Issues · Fixes**;
  - a before/after headline ("I built a RAG system: retrieval accuracy 61% → 85%").

  The video's description lists tools including **Python, PostgreSQL, Pydantic, Ollama, GitHub Actions**. Treat
  these as candidates for the decisions in §5, not requirements. If Bishow pastes the transcript, add what
  matters to `docs/JOURNAL.md`.
- **Bishow's strengths to build on, not re-teach:** grounding answers in real data, validating model output
  after generation, eval harnesses with deterministic rules plus an LLM judge, prompt caching, model routing,
  cost per conversation. His production work is proprietary, so **this project is where those skills become
  visible**. Go deeper than a tutorial on exactly these points.
- **How it will be shown:** the mentor turns this project into a case study on Bishow's portfolio site. Rule
  there: every number needs a source. Anything not in `SHOWCASE.md` with a result-file link will not appear.

---

## 5. Open decisions (make each with Bishow, record each as an ADR)

| # | Decision | Options to present (verify facts first) | When |
| --- | --- | --- | --- |
| D1 | **Database and dataset** | (a) A real public e-commerce dataset, e.g. the Olist Brazilian e-commerce data. It has natural ambiguity: several order dates, payment vs item value, `customer_id` vs `customer_unique_id`, seller vs customer location. **Check its licence.** (b) Chinook / Northwind: small and familiar, but little real ambiguity. (c) A synthetic schema: full control, but it must be labelled synthetic. (d) Plus, optionally, a public ambiguity benchmark (AmbiQT, AMBROSIA) as an outside check: verify they exist, their licence and their format first | M0 |
| D2 | **Database engine** | PostgreSQL (production-realistic: read-only role, `statement_timeout`; in the video's tool list) vs SQLite / DuckDB (zero-setup demo, easy CI) | M0 |
| D3 | **Models** | Claude API vs a local model via Ollama, **or both, measured on the same eval** (accuracy vs latency vs $: a ready-made trade-off chart). Model routing: a small model for detection, a larger one for SQL | M0, revisit M4 |
| D4 | **Orchestration** | Plain Python + Pydantic structured outputs vs LangChain / LangGraph / LlamaIndex. Trade-off: control and explainability vs speed of building | M0 |
| D5 | **Evals and tracing** | Own harness (pytest-style) + LangSmith, Langfuse or OpenTelemetry. LLM-as-judge only where rules can't judge (quality of a clarifying question), with a human-agreement check on a sample | M1 |
| D6 | **Simulated user for evals** | Rule-based (answers with the labelled intended reading) vs an LLM playing the user (realistic but biased and noisy) | M1 |
| D7 | **Clarification policy** | The options in §2 | M4 |
| D8 | **Showcase format** | Web app with a public preview link + README case study + a 2–3 min walkthrough video. **Mentor's recommendation: not a `.exe`**: reviewers won't run an unknown executable, and Windows SmartScreen blocks it. A live demo needs a spend cap, rate limits and a "replay" mode that works without an API key | M5 |

Build the core as a library with a thin API, so the decision on D8 can't block anything before M5.

---

## 6. Milestones and gates

Each milestone ends the same way: run the eval → save the result file → update `STATUS.md` and the journal →
write "**Ready for mentor review: M#**" in `STATUS.md` → Bishow tells the mentor. Don't start the next
milestone while `MENTOR.md` lists open must-fix items for the current one.

| | Milestone | Deliverables | Gate (the mentor checks) |
| --- | --- | --- | --- |
| **M0** | Foundations | ADRs for D1–D4 · repo skeleton · `.gitignore`, `.env.example`, licence · database loaded with documented setup · `STATUS.md`, `docs/JOURNAL.md` | Fresh clone to running database in ≤ 3 documented commands; personal git identity on every commit; no secrets |
| **M1** | **Eval set before the engine** | `evals/` dataset (schema in §7) · labelling guide · dev/test split · harness that scores any pipeline · ADRs D5, D6 | Bishow has reviewed every ambiguous label; the mentor spot-checks 20 random items; the harness runs with one command |
| **M2** | Baseline (v0) | Naive pipeline: full schema in the prompt → SQL → execute · first full eval · error analysis | Honest numbers. This is the "before" in the headline: don't tune it to look bad |
| **M3** | Schema RAG (v1) | Retrieval of tables, columns, glossary, sample values, examples · recall@k · issue log for what broke | Retrieval recall measured; accuracy, latency and cost compared with v0 |
| **M4** | Clarification engine (v2) | Detection · question generation from real schema/data options · resolution · follow-ups · ADR D7 · **with vs without** comparison | Accuracy gain on ambiguous questions **and** unnecessary-question rate on clear ones, both reported; test split run once |
| **M5** | Production hardening (v3) | Guardrails · bounded self-correction · caching and routing · tracing · tests in CI (GitHub Actions) · Docker · ADR D8 | Destructive SQL provably blocked (tests); p50/p95 and $/query reported; CI green |
| **M6** | Showcase | Demo with a **with/without toggle**, showing the SQL, assumptions, latency and cost for each answer · README case study · `SHOWCASE.md` · video | The mentor clones, runs and re-runs the evals; the numbers match the result files |

Each version with a full eval run gets a tag: `v0-baseline`, `v1-rag`, `v2-clarify`, `v3-hardened`. Bishow
creates the tags; you suggest them in `STATUS.md`. Each eval result file records the commit it ran on.

---

## 7. Evaluation spec (the minimum; propose improvements to Bishow)

**Item format** (`evals/data/*.jsonl`, one item per line):
`id`, `question`, `category` (`clear` | `ambiguous` | `unanswerable` | `follow_up`), `ambiguity_type`,
`interpretations` (list of `{id, description, gold_sql}`), `intended` (the reading the simulated user wants),
`expected_behavior` (`answer` | `clarify` | `refuse`), `split` (`dev` | `test`), `source`, `notes`.

**Size:** start with at least ~120 items, roughly 40% ambiguous, 45% clear and 15% unanswerable, split evenly
between dev and test. Grow the set when error analysis shows a gap, and log why.

**Metrics** (always reported per category, never only overall):
- **Execution accuracy**: the result set equals gold (order-insensitive unless the question implies order;
  float tolerance stated).
- On ambiguous items: accuracy **without** clarification (one shot) vs **with** it (after the simulated user
  answers).
- **Confidently-wrong rate**: answered without asking, and wrong. This is the one users feel.
- Clarification **precision** (asked when it was needed / all questions asked) and **recall** (asked / all
  cases that needed it); **unnecessary-question rate** on clear items.
- Unanswerable items handled honestly (explained, not invented).
- Schema retrieval **recall@k** for gold tables and columns.
- SQL validity: parses, executes.
- Turns per answer; **latency** p50 / p95, end to end and per stage; **tokens and $ per query**; **$ per
  correct answer**.

**After every run:** group the failures into classes, write the top classes into `docs/issues/`, fix one class
at a time, and re-run.

---

## 8. Architecture sketch (a starting point, not a decision)

```
question (+ conversation state)
  → schema retrieval (RAG: tables, columns, glossary, sample values, examples)
  → ambiguity detection (structured output: type, candidate readings, confidence)
  → [clarify ⇄ user]  or  [assume + disclose]          ← policy D7
  → SQL generation (structured output)
  → validation (e.g. sqlglot: one SELECT only, allow-listed tables, LIMIT added)
  → execution (read-only role, statement timeout, row cap)
  → bounded self-correction on errors (max N retries, logged)
  → answer + SQL + assumptions + trace id
```

Every stage is timed and costed, and its tokens are counted. One trace per request. Keep the stages as plain,
testable functions so the eval harness can switch any of them on or off: that is how "with vs without" is
measured.

---

## 9. Teaching Bishow (part of the job, not an extra)

- **Before** building a component: explain in ≤ 6 lines what it does, why, and which options were rejected.
- **After**: show how to run it and what to look at in the output.
- **At each milestone gate**: ask Bishow 3 "explain it back" questions about what was just built. Record his
  answers in `docs/LEARNING.md` and correct anything he got wrong, kindly and precisely.
- Keep `docs/INTERVIEW.md` growing: likely interview questions and **his** answers. Seed questions: How do
  you know the clarification engine helps? Why not just use a bigger model? What if the user ignores the
  question? How do you stop destructive SQL? What does one query cost, and why? What would you do with another
  month?
- Point him to primary sources (official docs, the papers) rather than blog summaries.

---

## 10. Showcase deliverables (M6)

**README as a case study**, in this order:
1. The problem in one paragraph, plain words.
2. Demo GIF and the live link.
3. The headline before/after chart.
4. How it works (diagram).
5. 3 decisions with their trade-offs.
6. 3–5 issues → fixes, with numbers.
7. Eval method.
8. Results table linked to the result files.
9. Latency and cost.
10. Limits and what's next.
11. How to run it.

**`SHOWCASE.md` (for the mentor and the portfolio site):**
- A 2-sentence plain summary.
- The headline numbers, each linked to its result file.
- 3 decisions, 3 issues → fixes, and the stack.
- The links, plus screenshot and GIF paths.
- A "tools I used and what each taught me" table.

---

## 11. Talking to the mentor

- **`MENTOR.md`**: written by the mentor only. Must-fix items block the next milestone; should-fix items are
  advice. **Don't edit it.**
- **`STATUS.md`**: yours. Sections:
  - Current milestone · Done since last review
  - Latest eval (table + result file)
  - Open questions for Bishow · Open questions for the mentor
  - Responses to mentor review (item by item)
  - Ready to commit (files + suggested message; Bishow commits)
  - **Ready for mentor review: yes/no**
- **`docs/JOURNAL.md`**: a dated entry per working session: what we did, what broke, what we learned.
- If you disagree with the mentor, say why in `STATUS.md`. Bishow settles it.

---

## 12. What the mentor will reject

- A number without a result file and a command that reproduces it.
- Prompts tuned on the test split, or labels changed to pass.
- A decision with no alternatives considered, or no stated trade-off.
- Issue logs written after the fact with no evidence (eval case, run, commit).
- A demo that "works" with no eval behind it.
- Overall accuracy shown without the per-category breakdown and the unnecessary-question rate.
- Secrets in git, or a commit made under the work identity.
- Framework-heavy code Bishow can't walk through line by line.
- Copying a tutorial or another repo's pipeline wholesale (borrowing ideas with credit is fine).

---

## 13. Notes added at Bishow's request (by the project session)

### 13.1 Where we stopped (16 Dec 2026). Read this before anything else.

- **M0 is built and tested** but not closed. Olist is loaded in Postgres 18 (Docker) with a SELECT-only role;
  22 tests pass; ADRs 0001–0004 exist. Committed and pushed as `d0a4e9d`. Detail: `STATUS.md`,
  `docs/JOURNAL.md`.
- **Bishow chose D1 (Olist), D2 (Postgres in Docker) and D4 (plain Python + Pydantic) by picking the
  recommended option before anyone had explained what they were.** He said so: he didn't know what Olist
  or Pydantic was. Those three ADRs are marked *provisional*. D3 (Claude now, Ollama later) is his own call,
  in his own words.
- **A teaching session had just started.** He was given plain explanations of all three choices (summary in
  `docs/JOURNAL.md`, 16 Dec, "Later the same day") and two tasks, still unanswered:
  1. Run the two "orders in Nov 2017" queries himself: 7,544 by purchase date vs 4,670 by delivery date.
  2. Now that he understands D1, D2 and D4, confirm or change each one, with one sentence per choice on why,
     in his own words.
- **Next session, in this order:** (1) the identity check (§3); (2) pick the teaching up from those two tasks;
  (3) write his reasons into ADRs 0001, 0002 and 0004 and remove "provisional", or rework a decision if he
  changes it; (4) teach the read-only role and the checksums, then ask the 3 M0 questions in `docs/LEARNING.md`;
  (5) mark M0 ready for mentor review. **M1 does not start before that.**

### 13.2 Setting up on the home PC (from 17 Dec 2026)

Needs git, Docker Desktop and [uv](https://docs.astral.sh/uv/). In PowerShell:

```powershell
git clone https://github.com/bishowlamichhane/Text-to-SQL-with-Clarification-Engine.git
cd Text-to-SQL-with-Clarification-Engine
git config user.name "bishowlamichhane"                 # a clone does not copy the identity:
git config user.email "lamichhanebisho4545@gmail.com"   # set it for this repo, every new clone
cp .env.example .env
docker compose up -d --wait
uv run python -m t2s.db.load_olist                      # downloads Olist and loads it (~40 s)
uv run python -m pytest                                 # expect: 22 passed
```

- The Smart App Control workaround (venv on `C:`, local `.vscode/settings.json`) was for the **first PC
  only**. Don't add it at home unless you see "An Application Control policy has blocked this file"
  (README, Windows note).
- `.env` and `data/raw/` are never committed, so the home PC needs the steps above even though the code is on
  GitHub.

### 13.3 How to work with Bishow (learned 16 Dec)

- **Teach from the ground up and check, don't assume.** His production AI experience (§0, §4) is real, but the
  names of Python data tools and datasets may be new to him: on 16 Dec he didn't know Olist or Pydantic.
  Explain one concept at a time in plain words, use an example from this project's own data, give him a
  command to run himself, then ask him to say it back.
- **Teach before asking for a decision.** Don't hand him a multiple-choice decision about things he hasn't
  been taught. On 16 Dec that produced choices he couldn't explain.
- **Terminal:** give PowerShell commands and say which terminal to use (Cursor terminal panel → the arrow next
  to `+` → PowerShell). He once ran a PowerShell command in an MSYS2 bash terminal.
- He wants to be guided step by step: say what to do, in order, and what he should see.

### 13.4 D3 (models): Claude only for now; Claude + Ollama later

Bishow plans to add a local model via **Ollama**, measured on the same eval as Claude (accuracy vs latency
vs $), on his **home PC**, which he says meets Ollama's hardware requirements. Check its GPU against
<https://docs.ollama.com/gpu> when we get there (after the M2 baseline). The first PC (Ryzen 5 5600GT,
integrated graphics) has no GPU that Ollama supports on Windows. Keep every model call behind one small
module, so Ollama becomes a second implementation, not a rewrite. See
`docs/decisions/0003-models-claude-first.md`.
