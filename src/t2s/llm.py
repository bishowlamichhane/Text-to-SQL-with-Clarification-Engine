"""The only module that talks to a model. Everything else calls `ask()`.

Three things happen around every call:
- budget: total spend is kept in a ledger, and no call starts once it reaches T2S_BUDGET_USD;
- cache: an identical request is answered from disk, so re-running an eval costs nothing;
- accounting: tokens, $ and latency come back with the answer.
"""

import datetime as dt
import hashlib
import json
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TypeVar

import anthropic
from pydantic import BaseModel, ValidationError

from t2s.config import Settings

SQL_MODEL = "claude-opus-5-6"
SMALL_MODEL = "claude-haiku-5-5"

# $ per million tokens: (input, output, cache write 5 min, cache read). Haiku's rates are for prompts <= 100K tokens.
# Source: https://platform.claude.com/docs/en/about-claude/pricing
PRICES = {
    "claude-opus-5-6": (4.00, 20.00, 5.00, 0.20),
    "claude-sonnet-5-6": (2.00, 10.00, 2.50, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
}
MAX_TOKENS = 16_000  # thinking counts towards this, so leave room

T = TypeVar("T", bound=BaseModel)


class BudgetExceededError(RuntimeError):
    pass


@dataclass(frozen=True)
class Usage:
    model: str
    input_tokens: int
    output_tokens: int
    cache_write_tokens: int
    cache_read_tokens: int
    cost_usd: float
    seconds: float


class ModelOutputError(RuntimeError):
    """The model stopped without a usable answer (refusal, cut off, or it didn't fit the schema).

    It was billed all the same, so the usage travels with the error.
    """

    def __init__(self, message: str, usage: Usage) -> None:
        super().__init__(message)
        self.usage = usage


@dataclass(frozen=True)
class Reply[T: BaseModel]:
    value: T
    usage: Usage
    from_cache: bool


def cost_usd(model: str, inp: int, out: int, cache_write: int, cache_read: int) -> float:
    p_in, p_out, p_write, p_read = PRICES[model]
    return (inp * p_in + out * p_out + cache_write * p_write + cache_read * p_read) / 1_000_000


class LLM:
    def __init__(self, settings: Settings, *, use_cache: bool = True) -> None:
        self._client = anthropic.Anthropic(
            api_key=settings.anthropic_api_key.get_secret_value() if settings.anthropic_api_key else None,
            timeout=180.0,
            max_retries=4,
        )
        self._budget = settings.t2s_budget_usd
        self._dir = settings.cache_dir
        self._dir.mkdir(parents=True, exist_ok=True)
        self._ledger = self._dir / "ledger.jsonl"
        self._use_cache = use_cache
        self._lock = threading.Lock()
        self.run_usd = 0.0  # spent by this object only

    @property
    def spent_usd(self) -> float:
        """Read from the shared ledger every time, so runs side by side respect one cap together."""
        return sum(row["cost_usd"] for row in read_ledger(self._ledger))

    def ask(self, *, model: str, system: str, user: str, schema: type[T], effort: str, purpose: str) -> Reply[T]:
        request = {
            "model": model,
            "max_tokens": MAX_TOKENS,
            # The schema description is the same on every call, so it is cached at a tenth of the price or less.
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": user}],
            "output_config": {
                "effort": effort,
                "format": {"type": "json_schema", "schema": anthropic.transform_schema(schema)},
            },
        }
        key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()[:32]
        path = self._dir / f"{key}.json"
        if self._use_cache and path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            return Reply(schema.model_validate_json(saved["text"]), Usage(**saved["usage"]), from_cache=True)

        if (spent := self.spent_usd) >= self._budget:
            raise BudgetExceededError(f"spent ${spent:.2f} of the ${self._budget:.2f} budget (T2S_BUDGET_USD)")

        started = time.perf_counter()
        response = self._client.messages.create(**request)
        seconds = round(time.perf_counter() - started, 3)

        u = response.usage
        write, read = u.cache_creation_input_tokens or 0, u.cache_read_input_tokens or 0
        usage = Usage(
            model=response.model,
            input_tokens=u.input_tokens,
            output_tokens=u.output_tokens,
            cache_write_tokens=write,
            cache_read_tokens=read,
            cost_usd=cost_usd(model, u.input_tokens, u.output_tokens, write, read),
            seconds=seconds,
        )
        # Recorded before the answer is checked: a refused or cut-off reply is billed too.
        self._record(usage, purpose, response.stop_reason)
        if not response.model.startswith(model):
            raise ModelOutputError(f"asked for {model}, served by {response.model}", usage)
        if response.stop_reason != "end_turn":
            raise ModelOutputError(f"stopped with {response.stop_reason}", usage)
        text = next((b.text for b in reversed(response.content) if b.type == "text"), "")
        try:
            value = schema.model_validate_json(text)
        except ValidationError as err:
            raise ModelOutputError(f"reply does not fit {schema.__name__}: {err}", usage) from err
        path.write_text(json.dumps({"text": text, "usage": asdict(usage)}), encoding="utf-8")
        return Reply(value, usage, from_cache=False)

    def _record(self, usage: Usage, purpose: str, stop_reason: str | None) -> None:
        row = {
            "at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "purpose": purpose,
            "stop_reason": stop_reason,
            **asdict(usage),
        }
        with self._lock:
            self.run_usd += usage.cost_usd
            with self._ledger.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")


def read_ledger(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
