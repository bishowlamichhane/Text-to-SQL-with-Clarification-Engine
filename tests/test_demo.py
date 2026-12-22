"""The public page is built from the saved runs and shows the same numbers. No model."""

import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from t2s.compare import same_result
from t2s.config import Settings
from t2s.db.execute import DatabaseUnavailableError, run_select
from t2s.demo.build import CHART, PAGE, chart_svg, load, page_data

RESULTS = Path("evals/results")


def _path(name: str) -> Path:
    return next(RESULTS.glob(f"*-{name}.json"))


def _read(name: str) -> dict:
    return json.loads(_path(name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def data() -> dict:
    return load(_path("baseline-test"), _path("engine-test"))


def test_published_page_matches_the_test_runs(data: dict) -> None:
    embedded = re.search(r'<script id="data" type="application/json">(.*?)</script>', PAGE.read_text(encoding="utf-8"))
    assert embedded is not None
    assert json.loads(embedded.group(1)) == json.loads(json.dumps(data))
    assert CHART.read_text(encoding="utf-8") == chart_svg(data)


def test_squares_on_the_page_add_up_to_the_reported_scores(data: dict) -> None:
    ambiguous = [i["meanings"] for i in data["items"] if i["category"] == "ambiguous"]
    for system, right in (("never", lambda m: m["never"]), ("asks", lambda m: m["asks"] != "no")):
        score = sum(sum(map(right, meanings)) / len(meanings) for meanings in ambiguous) / len(ambiguous)
        assert score == pytest.approx(data["summary"][system]["accuracy"]["ambiguous_any_reading"]["value"], abs=1e-4)


def test_engine_mistakes_are_shown(data: dict) -> None:
    wrong = {i["id"] for i in data["items"] if any(m["asks"] == "no" for m in i["meanings"])}
    assert wrong and wrong <= {i["id"] for i in data["items"] if i["mistake"]}


def test_opening_question_is_the_recorded_one_shortened(data: dict) -> None:
    item = next(i for i in data["items"] if i["id"] == data["start"]["item"])
    assert item["question"].startswith(data["start"]["question"].rstrip("?"))
    assert [m["right"]["rows"] for m in item["meanings"]] == [[[50864]], [[17273]]]
    assert (item["never"]["meaning"], [o["meaning"] for o in item["asks"]["options"]]) == (0, [0, 1])


def test_queries_are_laid_out_but_never_reworded(data: dict) -> None:
    baseline, engine = _read("baseline-test"), _read("engine-test")
    for item, never, asks in zip(data["items"], baseline["items"], engine["items"], strict=True):
        shown = [item["never"]["sql"], item["asks"]["sql"], *(o["sql"] for o in item["asks"]["options"])]
        recorded = [never["sql"], asks["sql"], *(o["sql"] for o in asks["options"])]
        for view, sql in zip(shown, recorded, strict=True):
            assert re.sub(r"\s", "", "".join(text for text, _ in view or [])) == re.sub(r"\s", "", sql or "")


def test_only_the_part_that_differs_is_highlighted(data: dict) -> None:
    revenue = next(i for i in data["items"] if i["id"] == "amb-009")
    marked = [[t for t, cls in o["sql"] if "m" in cls][0] for o in revenue["asks"]["options"]]
    assert marked == ["oi.price", "oi.price + oi.freight_value", "op.payment_value"]


def test_runs_cannot_be_swapped_or_mixed() -> None:
    baseline, engine, quiet = _read("baseline-test"), _read("engine-test"), _read("engine-test-clr-053-readings")
    with pytest.raises(ValueError):
        page_data(engine, baseline, quiet)
    with pytest.raises(ValueError):
        page_data(_read("baseline-dev"), engine, quiet)
    with pytest.raises(ValueError):
        page_data(baseline, engine, {**quiet, "run_id": "another-run"})


def test_same_answer_example_comes_from_the_run() -> None:
    quiet = _read("engine-test-clr-053-readings")
    item = next(i for i in _read("engine-test")["items"] if i["id"] == quiet["item"])
    assert (item["kind"], item["readings_considered"]) == ("answer", len(quiet["readings"]))
    assert item["question"] == quiet["question"] and item["sql"] == quiet["readings"][0]["sql"]
    assert all(r["result"]["rows"] == item["result"]["rows"] for r in quiet["readings"])


@pytest.mark.integration
def test_same_answer_example_still_holds_on_the_database() -> None:
    quiet = _read("engine-test-clr-053-readings")
    try:
        results = [run_select(Settings(), r["sql"]) for r in quiet["readings"]]  # type: ignore[call-arg]
    except (ValidationError, DatabaseUnavailableError) as err:
        pytest.skip(f"needs the loaded database: {err}")
    assert same_result(*results)
    assert [[list(row) for row in r.rows] for r in results] == [r["result"]["rows"] for r in quiet["readings"]]
