# Text-to-SQL with a Clarification Engine

Ask a database a question in plain English and get SQL plus an answer. When the question can be read more
than one way, the engine asks **one** targeted question instead of silently picking a reading.

**Why:** an ambiguous question produces SQL that runs and returns a confident number that may be the wrong
one. On the Olist e-commerce data used here, "how many orders in November 2017?" is **7,544** by purchase
date and **4,670** by delivery date. Both queries run without error. (Source:
[docs/research/2026-12-16-olist-profile.txt](docs/research/2026-12-16-olist-profile.txt).)

> **Status: the engine works and is measured on the dev split.** The frozen test split hasn't been run yet, so there is
> no headline number here. Progress: [STATUS.md](STATUS.md). Method: [evals/README.md](evals/README.md).

## Run it

Prerequisites: [Docker](https://docs.docker.com/get-docker/) and [uv](https://docs.astral.sh/uv/). The
same commands work in PowerShell and in a POSIX shell (macOS, Linux, Git Bash).

```bash
cp .env.example .env                    # local settings; edit the passwords if you like
docker compose up -d --wait             # start Postgres 18 on 127.0.0.1:55432
uv run python -m t2s.db.load_olist      # download Olist (no Kaggle account needed), load it, create the read-only role
```

Check it:

```bash
uv run python -m pytest                 # SQL guard, grader, engine logic, budget cap, read-only role
```

Ask your own question (needs an `ANTHROPIC_API_KEY` in `.env`; about a cent per question):

```bash
uv run python -m t2s.ask "How many bad reviews did we get?"
```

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

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
licensed CC BY-NC-SA 4.0. It is downloaded at setup and never committed. Details, attribution and checksums:
[data/README.md](data/README.md).

## Decisions so far

| # | Decision | Record |
| --- | --- | --- |
| D1 | Dataset: Olist | [0001](docs/decisions/0001-dataset-olist.md) |
| D2 | Engine: PostgreSQL in Docker | [0002](docs/decisions/0002-engine-postgresql.md) |
| D3 | Models: Claude now; Ollama comparison later | [0003](docs/decisions/0003-models-claude-first.md) |
| D4 | Orchestration: plain Python + Pydantic | [0004](docs/decisions/0004-orchestration-plain-python.md) |
| D5 | Evals: our own small harness | [0005](docs/decisions/0005-own-eval-harness.md) |
| D6 | Simulated user: a small model, checked by a rule | [0006](docs/decisions/0006-simulated-user.md) |
| D7 | Ask only when the readings disagree | [0007](docs/decisions/0007-ask-only-when-readings-disagree.md) |
| D8 | Public replay page + local live command | [0008](docs/decisions/0008-replay-demo.md) |

## Licence

Code: MIT ([LICENSE](LICENSE)). Data: its own licence, see above.
