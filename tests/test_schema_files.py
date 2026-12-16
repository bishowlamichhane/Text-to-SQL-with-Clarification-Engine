"""Unit tests: the loader's file list and schema.sql agree. No database needed."""

import re
from importlib.resources import files

from t2s.db.load_olist import SCHEMA, SOURCE_FILES


def test_every_source_file_has_a_table_in_schema_sql():
    schema_sql = files("t2s.db").joinpath("schema.sql").read_text(encoding="utf-8")
    tables_in_sql = set(re.findall(rf"CREATE TABLE {SCHEMA}\.(\w+)", schema_sql))
    tables_loaded = {source.table for source in SOURCE_FILES}
    assert tables_loaded == tables_in_sql


def test_source_files_are_unique_and_pinned():
    assert len({s.csv_name for s in SOURCE_FILES}) == len(SOURCE_FILES)
    assert len({s.table for s in SOURCE_FILES}) == len(SOURCE_FILES)
    for source in SOURCE_FILES:
        assert re.fullmatch(r"[0-9a-f]{64}", source.sha256), source.csv_name
        assert source.rows > 0
