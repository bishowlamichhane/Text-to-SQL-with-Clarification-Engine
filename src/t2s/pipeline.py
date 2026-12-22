"""The two systems the eval compares.

Baseline: question -> one SQL query -> answer. It never asks.

Clarification engine:
  1. One model call lists the sensible readings of the question, each with its own SQL.
  2. Every reading's SQL is run.
  3. If all results agree, answer: the ambiguity doesn't matter. If they differ, ask ONE question whose options
     are those readings.
  4. The user picks an option. Its SQL has already run, so the answer is instant and needs no second model call.
     Only a free-text reply ("none of these, I meant...") costs another call.
"""

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel

from t2s import prompts
from t2s.compare import same_result
from t2s.config import Settings
from t2s.db.execute import QueryResult, run_select
from t2s.llm import LLM, SQL_MODEL, ModelOutputError, Usage

EFFORT = "medium"
MAX_READINGS = 4


class OneQuery(BaseModel):
    sql: str | None
    explanation: str


class Reading(BaseModel):
    label: str
    sql: str


class Analysis(BaseModel):
    cannot_answer: str | None
    readings: list[Reading]
    question: str | None


@dataclass(frozen=True)
class Option:
    label: str
    sql: str
    result: QueryResult


@dataclass(frozen=True)
class Turn:
    """What the system says back to the user."""

    kind: Literal["answer", "question", "refusal", "error"]
    text: str
    sql: str | None = None
    result: QueryResult | None = None
    options: list[Option] = field(default_factory=list)
    readings_considered: int = 0
    usages: list[Usage] = field(default_factory=list)
    db_ms: float = 0.0


def answer_directly(llm: LLM, settings: Settings, question: str, *, model: str = SQL_MODEL) -> Turn:
    """The baseline."""
    try:
        reply = llm.ask(
            model=model,
            system=prompts.BASELINE,
            user=question,
            schema=OneQuery,
            effort=EFFORT,
            purpose="baseline",
        )
    except ModelOutputError as err:
        return Turn("error", f"model: {err}", usages=[err.usage])
    return _run_one(settings, reply.value, [reply.usage])


def ask_or_answer(llm: LLM, settings: Settings, question: str, *, model: str = SQL_MODEL) -> Turn:
    """The clarification engine's first turn."""
    try:
        reply = llm.ask(
            model=model,
            system=prompts.ANALYZE,
            user=question,
            schema=Analysis,
            effort=EFFORT,
            purpose="engine",
        )
    except ModelOutputError as err:
        return Turn("error", f"model: {err}", usages=[err.usage])
    analysis = reply.value
    if not analysis.readings:
        reason = analysis.cannot_answer or "I can't answer that from this database."
        return Turn("refusal", reason, usages=[reply.usage])

    tried = [Option(r.label, r.sql, run_select(settings, r.sql)) for r in analysis.readings[:MAX_READINGS]]
    db_ms = sum(option.result.ms for option in tried)
    distinct: list[Option] = []
    for option in tried:
        if option.result.ok and not any(same_result(option.result, seen.result) for seen in distinct):
            distinct.append(option)

    common = {"readings_considered": len(tried), "usages": [reply.usage], "db_ms": db_ms}
    if not distinct:
        return Turn("error", tried[0].result.error or "query failed", sql=tried[0].sql, **common)
    if len(distinct) == 1:
        only = distinct[0]
        return Turn("answer", only.label, sql=only.sql, result=only.result, **common)
    return Turn("question", analysis.question or "Which of these do you mean?", options=distinct, **common)


def choose(turn: Turn, index: int) -> Turn:
    """The user clicked an option (0-based). No model call: the query has already run."""
    option = turn.options[index]
    return Turn("answer", option.label, sql=option.sql, result=option.result)


def answer_reply(
    llm: LLM, settings: Settings, question: str, turn: Turn, reply_text: str, *, model: str = SQL_MODEL
) -> Turn:
    """The user typed their own reply instead of picking an option."""
    options = "\n".join(f"- {option.label}" for option in turn.options)
    user = f"Question: {question}\n\nWe asked: {turn.text}\n{options}\n\nThe user replied: {reply_text}"
    try:
        reply = llm.ask(
            model=model,
            system=prompts.RESOLVE,
            user=user,
            schema=OneQuery,
            effort=EFFORT,
            purpose="engine-reply",
        )
    except ModelOutputError as err:
        return Turn("error", f"model: {err}", usages=[err.usage])
    return _run_one(settings, reply.value, [reply.usage])


def _run_one(settings: Settings, query: OneQuery, usages: list[Usage]) -> Turn:
    if query.sql is None:
        return Turn("refusal", query.explanation, usages=usages)
    result = run_select(settings, query.sql)
    if not result.ok:
        return Turn("error", result.error or "query failed", sql=query.sql, usages=usages, db_ms=result.ms)
    return Turn("answer", query.explanation, sql=query.sql, result=result, usages=usages, db_ms=result.ms)
