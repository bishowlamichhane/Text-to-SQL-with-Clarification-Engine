"""The eval set's format (CLAUDE.md section 7) and how to load it."""

import hashlib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

DATASET = Path("evals/data/olist_v1.jsonl")

Split = Literal["dev", "test"]


class Interpretation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    description: str
    gold_sql: str
    also_accept: list[str] = []  # other SQL that is an equally right way to compute this same reading


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    question: str
    category: Literal["clear", "ambiguous", "unanswerable"]
    ambiguity_type: str | None
    interpretations: list[Interpretation]
    intended: str | None  # the reading most people would mean, by convention
    expected_behavior: Literal["answer", "clarify", "refuse"]
    split: Split
    source: str
    notes: str = ""


def load_items(split: Split | None = None, path: Path = DATASET) -> list[Item]:
    lines = path.read_text(encoding="utf-8").splitlines()
    items = [Item.model_validate_json(line) for line in lines if line.strip()]
    return [item for item in items if split is None or item.split == split]


def dataset_version(path: Path = DATASET) -> str:
    text = path.read_text(encoding="utf-8")  # read as text, so line endings don't change the version
    return hashlib.sha256(text.encode()).hexdigest()[:10]
