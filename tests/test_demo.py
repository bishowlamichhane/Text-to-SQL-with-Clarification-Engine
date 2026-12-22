"""The public page is built from the saved runs and shows the same numbers. No database, no model."""

import json
import re
from pathlib import Path

import pytest

from t2s.demo.build import PAGE, page_data

RESULTS = Path("evals/results")


def _run(name: str) -> dict:
    return json.loads(next(RESULTS.glob(f"*-{name}.json")).read_text(encoding="utf-8"))


def test_published_page_matches_the_test_runs() -> None:
    embedded = re.search(r'<script id="data" type="application/json">(.*?)</script>', PAGE.read_text(encoding="utf-8"))
    assert embedded is not None
    baseline, engine = _run("baseline-test"), _run("engine-test")
    assert json.loads(embedded.group(1)) == json.loads(json.dumps(page_data(baseline, engine)))


def test_engine_mistakes_are_shown() -> None:
    data = page_data(_run("baseline-test"), _run("engine-test"))
    wrong = {i["id"] for i in data["items"] if any(not o["correct"] for o in i["asks"]["outcomes"])}
    assert wrong and wrong <= {i["id"] for i in data["items"] if i["mistake"]}


def test_runs_cannot_be_swapped_or_mixed() -> None:
    baseline, engine = _run("baseline-test"), _run("engine-test")
    with pytest.raises(ValueError):
        page_data(engine, baseline)
    with pytest.raises(ValueError):
        page_data(_run("baseline-dev"), engine)
