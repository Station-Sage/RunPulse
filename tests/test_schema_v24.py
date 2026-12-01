"""스키마 v24 — chat_messages.client_msg_id·chat_threads 컬럼 (30-coach-chat design §6.2). v53 부터 표는 coach.db."""
import sqlite3

import pytest

from src.db_schema_v24 import ensure_v24
from src.db_setup import SCHEMA_VERSION, create_tables, migrate_db


def _cols(c, table, schema="coach"):
    return {r[1] for r in c.execute(f"PRAGMA {schema}.table_info({table})")}


def _new():
    c = sqlite3.connect(":memory:")
    create_tables(c)
    migrate_db(c)
    return c


def test_coach_tables_have_v24_columns():
    c = _new()
    assert {"client_msg_id", "parent_message_id", "followups_json"} <= _cols(c, "chat_messages")
    assert {"context_kind", "context_ref", "title_source", "pinned", "deleted_at"} <= _cols(c, "chat_threads")


def test_ensure_v24_adds_columns_to_legacy_tables():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE chat_messages (id INTEGER PRIMARY KEY, role TEXT, content TEXT, thread_id INTEGER)")
    c.execute("CREATE TABLE chat_threads (id INTEGER PRIMARY KEY, title TEXT)")
    ensure_v24(c)
    ensure_v24(c)
    assert "client_msg_id" in _cols(c, "chat_messages", "main")
    assert "context_kind" in _cols(c, "chat_threads", "main")


def test_migrate_from_23():
    c = sqlite3.connect(":memory:")
    create_tables(c)
    c.execute("PRAGMA user_version = 23")
    migrate_db(c)
    assert c.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION >= 24


def test_client_msg_id_unique_per_thread():
    c = _new()
    ins = "INSERT INTO chat_messages (role, content, thread_id, client_msg_id) VALUES ('user', 'x', ?, ?)"
    c.execute(ins, (1, "a"))
    c.execute(ins, (2, "a"))
    c.execute(ins, (1, None))
    c.execute(ins, (1, None))
    with pytest.raises(sqlite3.IntegrityError):
        c.execute(ins, (1, "a"))
