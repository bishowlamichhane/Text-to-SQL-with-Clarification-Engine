# 0004. Orchestration: plain Python + Pydantic (D4)

- **Status:** Provisional. Bishow picked the recommended option on 2026-12-16 before it had been explained to him; he will confirm or change it once taught (CLAUDE.md §13.1)
- **Date:** 2026-12-16
- **Decided by:** Bishow

## Context

The pipeline is a short chain of stages: retrieve schema → detect ambiguity → (ask ⇄ user) → generate SQL →
validate → execute → answer. The eval harness must be able to switch any stage on or off (that is how "with
vs without clarification" is measured), and Bishow must be able to explain every line (CLAUDE.md §3, rule 7).

## Options considered

1. **Plain Python + Pydantic.** Each stage is a small typed function; Pydantic models define every stage's
   input and output; the Anthropic SDK's `messages.parse()` returns validated Pydantic objects
   ([docs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)).
2. **LangGraph.** A graph of nodes over shared state, with built-in "pause execution, inspect or edit state,
   then continue" (human-in-the-loop) and checkpointing
   ([docs](https://docs.langchain.com/oss/python/langgraph/overview)). A natural fit for the clarify loop,
   but a framework to justify and to explain.
3. **LangChain / LlamaIndex SQL chains.** Fastest to a demo, but they hide schema retrieval and validation,
   the exact parts this project must show, and invite the mentor's "tutorial pipeline" rejection.

## Decision

Plain Python functions per stage, Pydantic models for stage inputs and outputs and for every structured model
output, and the Anthropic SDK called directly. No orchestration framework. Adding one later needs a new ADR.

## Bishow's reason (his words)

> _Pending: Bishow to write one or two sentences._

## Trade-offs accepted

- **We write the glue ourselves:** conversation state for the clarify loop and follow-ups, bounded retries,
  timing and token counting per stage, tracing hooks. More code to write and test.
- **No ready-made human-in-the-loop or checkpointing.** Our clarify loop is one question and one answer per
  turn, so a small state object should be enough; if it isn't, that is a signal (below).
- **No library of integrations** (vector stores, other model providers). Each one we need is a small module of
  our own, starting with Ollama later (ADR 0003).

## We'll know this was wrong if…

- Issue logs show that more than 2 bugs were rooted in our own orchestration or state code rather than in the
  stages themselves.
- Multi-turn follow-ups (M4) need resumable, persisted conversations that we end up re-implementing
  checkpoint by checkpoint.

## Sources

- Structured outputs: <https://platform.claude.com/docs/en/build-with-claude/structured-outputs>
- LangGraph overview: <https://docs.langchain.com/oss/python/langgraph/overview> (checked 2026-12-16)
