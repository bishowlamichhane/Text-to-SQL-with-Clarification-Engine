"""The engine's decisions, with a scripted model and a scripted database: no API calls, no Postgres."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from t2s import llm as llm_module
from t2s import pipeline
from t2s.config import Settings
from t2s.db.execute import QueryResult
from t2s.llm import LLM, BudgetExceededError, ModelOutputError, Reply, Usage
from t2s.pipeline import Analysis, OneQuery, Reading, ask_or_answer, choose

USAGE = Usage("m", 1, 1, 0, 0, 0.001, 0.5)
SETTINGS = Settings(postgres_password="x", reader_password="x", _env_file=None)  # type: ignore[call-arg]


class FakeLLM:
    def __init__(self, value) -> None:
        self.value, self.calls = value, 0

    def ask(self, **kwargs) -> Reply:
        self.calls += 1
        if isinstance(self.value, Exception):
            raise self.value
        return Reply(self.value, USAGE, from_cache=False)


@pytest.fixture(autouse=True)
def database(monkeypatch: pytest.MonkeyPatch) -> None:
    """The 'SQL' is just the number to return; 'bad' fails."""

    def fake(settings, sql: str) -> QueryResult:
        return QueryResult(error="boom") if sql == "bad" else QueryResult(["n"], [(int(sql),)])

    monkeypatch.setattr(pipeline, "run_select", fake)


def analysis(*sqls: str, cannot: str | None = None) -> FakeLLM:
    readings = [Reading(label=f"reading {i}", sql=s) for i, s in enumerate(sqls)]
    return FakeLLM(Analysis(cannot_answer=cannot, readings=readings, question="Which?"))


def test_asks_when_the_readings_disagree() -> None:
    turn = ask_or_answer(analysis("7544", "4670"), SETTINGS, "q")
    assert turn.kind == "question"
    assert [o.label for o in turn.options] == ["reading 0", "reading 1"]


def test_answers_without_asking_when_the_readings_agree() -> None:
    turn = ask_or_answer(analysis("10", "10", "10"), SETTINGS, "q")
    assert (turn.kind, turn.readings_considered) == ("answer", 3)


def test_identical_results_become_one_option() -> None:
    assert len(ask_or_answer(analysis("1", "1", "2"), SETTINGS, "q").options) == 2


def test_a_reading_whose_sql_fails_is_not_offered() -> None:
    assert ask_or_answer(analysis("5", "bad"), SETTINGS, "q").kind == "answer"
    assert ask_or_answer(analysis("bad"), SETTINGS, "q").kind == "error"


def test_declines_when_the_data_is_missing() -> None:
    turn = ask_or_answer(analysis(cannot="There is no cost data."), SETTINGS, "q")
    assert (turn.kind, turn.text) == ("refusal", "There is no cost data.")


def test_picking_an_option_needs_no_model_call() -> None:
    fake = analysis("7544", "4670")
    answer = choose(ask_or_answer(fake, SETTINGS, "q"), 1)
    assert answer.result is not None and answer.result.rows == [(4670,)]
    assert fake.calls == 1


def test_a_failed_model_reply_is_an_error_turn_that_still_counts_its_cost() -> None:
    turn = ask_or_answer(FakeLLM(ModelOutputError("stopped with refusal", USAGE)), SETTINGS, "q")
    assert turn.kind == "error" and turn.usages == [USAGE]


def _client(tmp_path: Path, stop_reason: str = "end_turn", budget: float = 1.0) -> tuple[LLM, list]:
    settings = SETTINGS.model_copy(update={"cache_dir": tmp_path, "t2s_budget_usd": budget})
    client, sent = LLM(settings), []

    def create(**request):
        sent.append(request)
        usage = SimpleNamespace(
            input_tokens=100_000,
            output_tokens=10_000,
            cache_creation_input_tokens=0,
            cache_read_input_tokens=0,
        )
        text = SimpleNamespace(type="text", text='{"sql": "1", "explanation": "x"}')
        return SimpleNamespace(model="claude-opus-5-6", usage=usage, stop_reason=stop_reason, content=[text])

    client._client = SimpleNamespace(messages=SimpleNamespace(create=create))  # type: ignore[assignment]
    return client, sent


def _ask(client: LLM, user: str) -> Reply:
    return client.ask(model="claude-opus-5-6", system="s", user=user, schema=OneQuery, effort="medium", purpose="test")


@pytest.fixture(autouse=True)
def no_real_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(llm_module.anthropic, "Anthropic", lambda **kwargs: None)


def test_budget_cap_stops_new_calls_but_not_cached_ones(tmp_path: Path) -> None:
    client, sent = _client(tmp_path, budget=0.5)
    assert _ask(client, "a").usage.cost_usd == pytest.approx(0.60)  # 100k in at $4/M + 10k out at $20/M
    assert _ask(client, "a").from_cache
    with pytest.raises(BudgetExceededError):
        _ask(client, "b")
    assert len(sent) == 1


def test_spend_survives_a_restart(tmp_path: Path) -> None:
    _ask(_client(tmp_path)[0], "a")
    assert _client(tmp_path)[0].spent_usd == pytest.approx(0.60)


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens", "schema_enforcement_failed"])
def test_an_unusable_reply_is_billed_but_never_cached(tmp_path: Path, stop_reason: str) -> None:
    client, sent = _client(tmp_path, stop_reason, budget=5)
    for _ in range(2):
        with pytest.raises(ModelOutputError):
            _ask(client, "a")
    assert len(sent) == 2 and client.spent_usd == pytest.approx(1.20)


def test_two_runs_side_by_side_share_one_cap(tmp_path: Path) -> None:
    first, second = _client(tmp_path, budget=0.5)[0], _client(tmp_path, budget=0.5)[0]
    _ask(first, "a")
    with pytest.raises(BudgetExceededError):
        _ask(second, "b")
