"""스키마 v23 — chat_messages 엔진 컬럼·coach_consent (30-coach-chat design §4.3·§6.2). v53 부터 표는 coach.db."""
import sqlite3

from src.db_schema_v23 import ensure_v23
from src.db_setup import SCHEMA_VERSION, create_tables, migrate_db


def _cols(c, table, schema="coach"):
    return {r[1] for r in c.execute(f"PRAGMA {schema}.table_info({table})")}


def _new():
    c = sqlite3.connect(":memory:")
    create_tables(c)
    migrate_db(c)
    return c


def test_coach_tables_have_v23_columns_and_consent():
    c = _new()
    assert {"status", "engine_json", "as_of", "sent_scope_json"} <= _cols(c, "chat_messages")
    assert {"provider", "exclude_notes", "tools_enabled", "fallback_enabled"} <= _cols(c, "coach_consent")


def test_ensure_v23_adds_columns_to_legacy_table_only():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE chat_messages (id INTEGER PRIMARY KEY, role TEXT, content TEXT)")
    ensure_v23(c)
    ensure_v23(c)
    assert "engine_json" in _cols(c, "chat_messages", "main")
    empty = sqlite3.connect(":memory:")
    ensure_v23(empty)   # 옛 표가 없으면 아무것도 만들지 않는다
    assert empty.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] == 0


def test_migrate_from_22():
    c = sqlite3.connect(":memory:")
    create_tables(c)
    c.execute("PRAGMA user_version = 22")
    migrate_db(c)
    assert c.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION >= 23


def test_consent_single_row_only():
    c = _new()
    c.execute("INSERT INTO coach_consent (provider) VALUES ('gemini')")
    try:
        c.execute("INSERT INTO coach_consent (id, provider) VALUES (2, 'groq')")
        raise AssertionError("id=2 허용됨")
    except sqlite3.IntegrityError:
        pass
