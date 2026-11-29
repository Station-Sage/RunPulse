"""스키마 v52 — daily_wellness_source(가산·멱등)."""
import sqlite3

import pytest

from src.db_schema_v52 import ensure_v52
from src.db_setup import PIPELINE_TABLES, SCHEMA_VERSION


def test_additive_and_idempotent():
    c = sqlite3.connect(":memory:")
    ensure_v52(c)
    c.execute("INSERT INTO daily_wellness_source(date, column_name, provider) VALUES ('2026-01-01','steps','garmin')")
    ensure_v52(c)
    assert c.execute("SELECT count(*) FROM daily_wellness_source").fetchone()[0] == 1
    with pytest.raises(sqlite3.IntegrityError):
        c.execute("INSERT INTO daily_wellness_source(date, column_name, provider) VALUES ('2026-01-01','steps','intervals')")


def test_fresh_db_has_table(db_conn):
    assert SCHEMA_VERSION >= 52
    assert "daily_wellness_source" in PIPELINE_TABLES
    assert db_conn.execute("SELECT 1 FROM sqlite_master WHERE name='daily_wellness_source'").fetchone()
