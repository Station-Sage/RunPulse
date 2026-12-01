"""scripts/coach_db_rollback — coach.db 의 내용(이전 뒤의 새 대화 포함)을 running.db 로 되돌리고 다시 올릴 수 있다."""
import sqlite3
from pathlib import Path

import pytest

from scripts import coach_db_rollback as rb
from src import db_coach
from src.ai_worker import queue_store as qs
from src.db_setup import ensure_schema_current
from src.services import coach_service
from tests.coach_legacy_db import TABLES, legacy_columns, new_legacy_db, snapshot


def _migrate(path):
    conn = sqlite3.connect(path)
    try:
        ensure_schema_current(conn)
    finally:
        conn.close()


def _talk(path, text):
    conn = sqlite3.connect(path)
    try:
        return coach_service.create_thread(conn, text)
    finally:
        conn.close()


def _version(path) -> int:
    conn = sqlite3.connect(path)
    try:
        return conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()


def test_tables_match_the_app():
    from src.db_coach_schema import TABLES as APP_TABLES
    assert rb.TABLES == APP_TABLES and rb.SUFFIX == db_coach.LEGACY_SUFFIX


def test_roundtrip_keeps_new_conversations(tmp_path):
    db = new_legacy_db(tmp_path)
    cols = legacy_columns(db)
    _migrate(db)
    sent = _talk(db, "이전 뒤 질문")
    coach = db_coach.path_for(db)
    live = snapshot(coach, columns=cols)
    assert rb.rollback(Path(db), apply=True)["chat_messages"] == len(live["chat_messages"])
    assert _version(db) == 52 and db_coach.state_of(coach) == 0
    assert snapshot(db) == live and legacy_columns(db) == cols
    conn = sqlite3.connect(db)
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not any(n.endswith(db_coach.LEGACY_SUFFIX) for n in names)
    conn.execute("DELETE FROM chat_messages WHERE id = ?", (sent["assistant_message"]["id"],))
    new_id = conn.execute("INSERT INTO chat_messages (role, content) VALUES ('user','옛 코드')").lastrowid
    assert new_id == sent["assistant_message"]["id"] + 1   # 지운 id 를 다시 쓰지 않는다
    conn.commit()
    conn.close()
    again = snapshot(db)
    _migrate(db)   # 다시 올리기 — running.db 내용으로 새로 채운다
    assert db_coach.state_of(coach) == db_coach.LIVE and snapshot(coach, columns=cols) == again


def test_dry_run_changes_nothing(tmp_path):
    db = new_legacy_db(tmp_path)
    _migrate(db)
    assert rb.rollback(Path(db))["chat_threads"] == 2
    assert _version(db) == 53 and db_coach.state_of(db_coach.path_for(db)) == db_coach.LIVE


def test_refuses_without_changing(tmp_path):
    db = new_legacy_db(tmp_path)
    with pytest.raises(rb.RollbackError, match="coach.db"):
        rb.rollback(Path(db), apply=True)
    _migrate(db)
    conn = db_coach.connect(db)
    qs.upsert_worker_state(conn, "w", pid=1, cli_version="2", active_jobs=0, started_at=qs.now_iso())
    conn.close()
    with pytest.raises(rb.RollbackError, match="코치 엔진"):
        rb.rollback(Path(db), apply=True)
    assert db_coach.state_of(db_coach.path_for(db)) == db_coach.LIVE and _version(db) == 53
    assert not set(TABLES) & set(
        r[0] for r in sqlite3.connect(db).execute("SELECT name FROM sqlite_master WHERE type='table'"))


def test_fresh_db_has_nothing_to_roll_back(tmp_path):
    db = tmp_path / "running.db"
    conn = sqlite3.connect(db)
    from src.db_setup import create_tables, migrate_db
    create_tables(conn)
    migrate_db(conn)
    conn.close()
    with pytest.raises(rb.RollbackError, match="옛 표"):
        rb.rollback(db, apply=True)


def test_command_line(tmp_path, capsys):
    db = new_legacy_db(tmp_path)
    _migrate(db)
    assert rb.main([str(db)]) == 0 and "확인만" in capsys.readouterr().out
    assert rb.main([str(db), "--apply"]) == 0 and "되돌림" in capsys.readouterr().out
    assert rb.main([str(db), "--apply"]) == 1
    assert rb.main([]) == 2
