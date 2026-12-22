# 0003. Models: Claude now, Ollama comparison later (D3)

- **Status:** Accepted
- **Date:** 2026-12-16
- **Decided by:** Bishow

## Context

The pipeline needs LLM calls for ambiguity detection, question generation and SQL generation. Cost and
latency are two of the five pillars, so the model choice must be measurable, not fixed by taste.

Prices from Anthropic's [pricing page](https://platform.claude.com/docs/en/about-claude/pricing), checked
2026-12-16, in $ per million tokens:

| Model | ID | Input | Output | Cache hit | Batch input / output |
| --- | --- | --- | --- | --- | --- |
| Claude Opus 5.5 | `claude-opus-5-5` | 4.00 | 20.00 | 0.20 | 2.00 / 10.00 |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | 2.00 | 10.00 | 0.10 | 1.00 / 5.00 |
| Claude Haiku 5.5 (prompts ≤ 100K tokens) | `claude-haiku-5-5` | 0.10 | 0.50 | 0.01 | 0.05 / 0.25 |

All three support structured outputs; the Python SDK's `client.messages.parse(..., output_format=Model)`
takes a Pydantic model and returns a validated object
([docs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)).

Bishow's current PC: AMD Ryzen 5 5600GT with integrated Radeon graphics, 15.4 GB RAM. Ollama's Windows AMD
support list covers Radeon RX 7000-series and PRO W7000 cards only ([docs](https://docs.ollama.com/gpu)),
so a local model here would most likely run on the CPU (not measured).

## Options considered

1. **Claude only, with measured routing.** A strong model for SQL so the baseline is credible; cheaper models
   tried on cheaper stages and kept only where the eval shows accuracy holds.
2. **Claude + a local model via Ollama, on the same eval.** Gives an accuracy vs latency vs $ chart. Costs an
   extra code path, and on this PC CPU-bound, slow runs.
3. **Local model only.** $0 per query and private; slow on this hardware, probably less accurate, and it
   leaves the cost pillar with nothing to optimise.

## Decision

**Claude API only for now.** A local model via **Ollama**, measured on the same eval, is planned for when
Bishow works from his home PC (noted at the end of CLAUDE.md). To keep that cheap:

- every model call goes through one small module, so Ollama becomes a second implementation, not a rewrite;
- every eval result file records the model ID per stage, the prices used, and the token counts.

**Still open, to settle before M2:** which model for each stage. Recommendation: SQL generation on Claude
Opus 5.5, so the baseline is strong and the headline can't be dismissed as "the baseline was weak"; try Haiku
5.5 and Sonnet 5.5 on detection at M4/M5 and keep them only where the eval allows.

**Update 2026-12-22: Claude Opus 5.6 replaces Opus 5.5 as the Opus model.** Bishow asked for builds to target
`claude-opus-5-6` from now on. No code or prompt called a model yet, so nothing had to be migrated. Which
model runs each stage is still settled before M2. What it means for the M2 code:

- Same price as Opus 5.5 ($4 / $20 per million tokens). It requires 30-day data retention.
- Structured outputs can end with `stop_reason: "schema_enforcement_failed"`: check `stop_reason` before
  parsing, and count these cases in the eval.
- Thinking can't be turned off. Start at effort `medium` (the default), set it explicitly, and compare levels on
  the dev split.
- Prompt lines from Anthropic's
  [Opus 5.6 prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6)
  are added only for a behavior seen in an eval run and confirmed by Bishow.

## Bishow's reason (his words)

> claude for now.
> i wanna d claude + Ollama later when i start work from my home pc.. which has those requirements.

## Trade-offs accepted

- **Every query costs money** and needs an API key or `ant auth login`. The cost per query and per eval run
  will be measured at M2, not estimated here.
- **No offline mode, and no "$0 per query" data point**, until the Ollama comparison exists.
- **Vendor dependency:** prices, rate limits and model behaviour can change. Every result file records model
  IDs and date, so old numbers stay interpretable.
- **The Batch API halves the price but hides real latency**, so it is only an option for eval runs that don't
  report latency. Decide at M2.

## We'll know this was wrong if…

- A full dev-split eval run costs more than the budget Bishow sets at M2, so iteration slows down.
- The later Ollama comparison shows a local model within a few points of Claude's accuracy at a fraction of
  the cost: then "Claude first" was a cost mistake for the demo.

## Sources

- Pricing: <https://platform.claude.com/docs/en/about-claude/pricing> (checked 2026-12-16)
- Structured outputs: <https://platform.claude.com/docs/en/build-with-claude/structured-outputs>
- Ollama GPU support: <https://docs.ollama.com/gpu>
