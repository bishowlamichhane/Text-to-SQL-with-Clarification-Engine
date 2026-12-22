# Text-to-SQL that asks first

"How many products did we sell in 2017?" On the real store data used here, that question has two right answers: 50,864 if
you count every item sold, or 17,273 if you count each product once. Normally, a text-to-SQL system guesses. The SQL runs,
the number looks fine, and it may answer a question nobody asked.

This engine works out every likely meaning, runs the SQL for each, and asks **one** question, but only when the answers
differ.

**[Try the replay](https://bishowlamichhane.github.io/Text-to-SQL-with-Clarification-Engine/)** (60 recorded test questions, with and without asking, mistakes included)

![One question with two right answers, first without asking, then with one clarifying question](docs/media/demo.gif)

[Watch the full video with sound](docs/media/demo.mp4) (one minute, AI voice).

## Result

![24 ambiguous questions as columns, one square per meaning. Green means you get the number you meant. Without asking, one square per column is green. With asking, most are](docs/results.svg)

Each column is one ambiguous question and each square is one thing the person could have meant. Every question counts the
same, and the ones the engine gets fully right come first.

60 test questions, run once per version. Both versions use the same model, data notes and settings.

| | Without asking | Asking first |
| --- | --- | --- |
| Ambiguous, averaged over every meaning (24) | 43.8% | **82.6%** |
| Ambiguous, the person means the most common one (24) | 70.8% (17) | **95.8%** (23) |
| Clear (27) | 100% | 100% |
| Not in the data, and says so (9) | 100% | 100% |
| Needless questions on clear items | 0 of 27 | 1 of 27 |
| Asked when it should have | never | 18 of 24 |
| First reply, median / 95th percentile | 1.7 s / 3.1 s | 2.2 s / 5.8 s |
| Running cost per question | 1× | 1.7× |

Result files: [without asking](evals/results/20261222T153421-baseline-test.json), [asking first](evals/results/20261222T153447-engine-test.json).

**A smarter model wouldn't close the gap.** One answer can't match two or three meanings, so a system that never asks can't
score above 43.8% on the first row. It scored exactly 43.8%. Its SQL is fine; it lacks something only the person knows.

## How it works

```mermaid
flowchart LR
    Q[Question] --> M["One model call:<br>every likely meaning, each with its SQL"]
    M -->|data isn't there| R[Say what is missing]
    M --> G["SQL guard, then<br>read-only database"]
    G --> D{"Do the answers differ?"}
    D -->|no| A[Answer]
    D -->|yes| C["Ask one question.<br>The options are those meanings"]
    C -->|click| A
```

A click is answered at once, because that SQL has already run. Only a typed reply needs a second model call. The code is
plain Python: [pipeline.py](src/t2s/pipeline.py) holds the whole flow.

## Three decisions

| Decision | Why | What it costs |
| --- | --- | --- |
| [Ask only when the answers differ](docs/decisions/0007-ask-only-when-readings-disagree.md) | An engine that always asks looks accurate and annoys everyone | Every meaning is written and run: about 1.7 times the price per question |
| [Score every meaning, not only the likely one](docs/decisions/0006-simulated-user.md) | Nobody can say we picked the meaning that suits us | A harder number to explain, so both views are reported |
| [Plain Python and Pydantic, no framework](docs/decisions/0004-orchestration-plain-python.md) | Every step can be read, tested and switched off | We wrote the cache, budget cap and eval runner ourselves |

All eight are in [docs/decisions](docs/decisions/README.md).

## Three problems and what they changed

1. **[A database failure was scored as a wrong answer.](docs/issues/0001-shared-memory-scored-as-wrong-answers.md)** A fake
   system that is always right scored 96% instead of 100%. Postgres had run out of shared memory and the scorer blamed the
   answer. Before the fix 0 of 4 of those runs scored 100% under load; after it, 4 of 4.
2. **[Our own answer key broke our own rule.](docs/issues/0002-gold-sql-broke-our-own-convention.md)** Clear questions scored
   74-78% because the models followed a rule that the answer key ignored. After fixing the notes: 100%.
3. **[A better prompt that we didn't keep.](docs/issues/0003-engine-settles-the-usual-reading-itself.md)** It caught 2 more
   ambiguous practice questions, but needless questions went from 1 to 5 of 27. That broke the 10% limit set beforehand, so
   we went back.

## How it was measured

- [120 questions](evals/README.md) about the Olist data: 48 ambiguous, 54 clear, 18 that the data can't answer. Half for
  practice, half held back for one final run. Every answer key is SQL that runs against the database.
- Answers are compared by value, not judged by a model. Two fake systems, one always right and one always wrong, check the
  scorer first.
- A small model plays the person and sees only the option labels, never the SQL or the results. It agreed with an exact
  rule in 41 of 45 cases.

## Safety

The model's SQL has to pass a [guard](src/t2s/sql_guard.py) (one SELECT, known tables, no risky functions). Then it runs as a
database user that can only read, with a 5-second limit and a row cap. [Tests](tests/test_database.py) try nine kinds of write
with read-only mode switched off, and all are refused.

## Limits

- 24 ambiguous test questions is a small sample. The 95% interval for the 39-point gain is about 29 to 48 points.
- The questions were written by the same AI model that is being tested, then reviewed by one person. They may share blind
  spots.
- The engine missed 6 of the 24, mostly about dates. "How many orders did we have in November 2017?" is one: it assumes the
  purchase date. That outcome was seen before the final run; the prompt was not changed because of it.
- The person in the test is simulated. Real people are less patient.
- 9 tables fit in one prompt. A larger database would need to look up the right tables first. That is the next step.

## Run it

You need [Docker](https://docs.docker.com/get-docker/) and [uv](https://docs.astral.sh/uv/). The commands work in PowerShell,
macOS and Linux.

```bash
cp .env.example .env                    # local settings; edit the passwords if you like
docker compose up -d --wait             # Postgres 18 on 127.0.0.1:55432
uv run python -m t2s.db.load_olist      # downloads the data (no Kaggle account needed) and loads it
uv run python -m pytest
```

Ask your own question. This needs an `ANTHROPIC_API_KEY` in `.env` and costs about a cent. Spending stops at a cap you set.

```bash
uv run python -m t2s.ask "How many bad reviews did we get?"
```

To run the evals: [evals/README.md](evals/README.md).

<details>
<summary>Without uv (plain pip)</summary>

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e . pytest
python -m t2s.db.load_olist
python -m pytest
```
</details>

<details>
<summary>Windows: "An Application Control policy has blocked this file"</summary>

That is Windows **Smart App Control** refusing unsigned files in the virtual environment (the venv's
`python.exe`, or compiled modules such as `pydantic_core`). On the machine this was built on it happened
only when the venv sat on a second drive (`D:`), not under the user profile on `C:`. Keep the code where it
is and put the venv on `C:`, in PowerShell:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\text-to-sql"   # this terminal only
```

Details: [docs/JOURNAL.md](docs/JOURNAL.md), 2026-12-16.
</details>

## Data and licence

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), about 100,000
real orders from 2016 to 2018, CC BY-NC-SA 4.0. It is downloaded at setup and never committed. The eval questions and results
derived from it carry the same licence ([details](data/README.md)). The code is [MIT](LICENSE).

Built by Bishow Lamichhane, with Claude Code as pair programmer.
