"""coach.db 이전(판 53, ADR-085) — 내용 보존, 중간 실패·동시 실행·잠금·옛 백업 복원, 새 DB."""
import sqlite3
import threading

import pytest

from src import db_coach
from src import db_schema_v53 as v53
from src.ai_worker import queue_store as qs
from src.db_setup import SCHEMA_VERSION, create_tables, ensure_schema_current, migrate_db
from tests.coach_legacy_db import TABLES, legacy_columns, new_legacy_db, snapshot


def _migrate(path, timeout=5.0):
    conn = sqlite3.connect(path, timeout=timeout)
    try:
        return ensure_schema_current(conn)
    finally:
        conn.close()


def _version(path) -> int:
    conn = sqlite3.connect(path)
    try:
        return conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()


def _main_tables(path) -> set:
    conn = sqlite3.connect(path)
    try:
        return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        conn.close()


def _exec(path, sql, args=()):
    conn = sqlite3.connect(path)
    try:
        conn.execute(sql, args)
        conn.commit()
    finally:
        conn.close()


def test_moves_rows_and_keeps_next_id(tmp_path):
    db = new_legacy_db(tmp_path)
    cols, before = legacy_columns(db), snapshot(db)
    assert _migrate(db) is True
    coach = db_coach.path_for(db)
    assert _version(db) == SCHEMA_VERSION and db_coach.state_of(coach) == db_coach.LIVE
    assert snapshot(coach, columns=cols) == before
    assert snapshot(db, suffix=db_coach.LEGACY_SUFFIX) == before   # 옛 표는 그대로 남는다
    assert not set(TABLES) & _main_tables(db)
    conn = db_coach.connect(db)
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    conn.execute("INSERT INTO chat_messages (role, content, thread_id) VALUES ('user', 'new', 1)")
    assert conn.execute("SELECT MAX(id) FROM chat_messages").fetchone()[0] == 4   # 지운 3 을 다시 쓰지 않는다
    conn.close()


def test_second_run_changes_nothing_and_does_not_need_the_write_lock(tmp_path):
    db = new_legacy_db(tmp_path)
    _migrate(db)
    _exec(db_coach.path_for(db), "UPDATE chat_threads SET title='이전 뒤' WHERE id=1")
    holder = sqlite3.connect(db, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    try:
        conn = sqlite3.connect(db, timeout=0.1)
        assert v53.ensure_v53(conn) is False   # 끝난 DB 는 읽기만
        conn.close()
    finally:
        holder.execute("ROLLBACK")
        holder.close()
    assert snapshot(db_coach.path_for(db))["chat_threads"][0][1] == "이전 뒤"


def test_locked_running_db_fails_cleanly_then_succeeds(tmp_path):
    db = new_legacy_db(tmp_path)
    holder = sqlite3.connect(db, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    conn = sqlite3.connect(db, timeout=0.2)
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        v53.ensure_v53(conn)
    conn.close()
    holder.execute("ROLLBACK")
    holder.close()
    assert _version(db) == 52 and set(TABLES) <= _main_tables(db)
    with pytest.raises(db_coach.CoachDbNotReady):   # 이전 전에는 어느 쪽으로도 열지 않는다
        db_coach.attach(sqlite3.connect(db))
    with pytest.raises(db_coach.CoachDbNotReady):
        db_coach.connect(db)
    assert _migrate(db) is True and _version(db) == SCHEMA_VERSION


def test_failure_between_copy_and_rename_copies_again(tmp_path):
    db = new_legacy_db(tmp_path)
    blocker = f"ai_outputs{db_coach.LEGACY_SUFFIX}"
    _exec(db, f"CREATE TABLE {blocker} (x)")   # 마지막 이름 바꾸기가 실패하게
    with pytest.raises(sqlite3.OperationalError):
        _migrate(db)
    coach = db_coach.path_for(db)
    assert _version(db) == 52 and set(TABLES) <= _main_tables(db)
    assert db_coach.state_of(coach) == db_coach.COPIED
    with pytest.raises(db_coach.CoachDbNotReady):
        db_coach.connect(db)
    _exec(db, f"DROP TABLE {blocker}")
    _exec(db, "INSERT INTO chat_messages (role, content, thread_id) VALUES ('user', '그 사이', 1)")
    cols, before = legacy_columns(db), snapshot(db)
    assert _migrate(db) is True
    assert snapshot(coach, columns=cols) == before


def test_failure_before_live_mark_is_healed_on_attach(tmp_path, monkeypatch):
    db = new_legacy_db(tmp_path)
    monkeypatch.setattr(v53, "_mark_live", lambda *a: None)   # 이름 바꾼 직후 죽음
    _migrate(db)
    assert _version(db) == SCHEMA_VERSION and db_coach.state_of(db_coach.path_for(db)) == db_coach.COPIED
    conn = db_coach.attach(sqlite3.connect(db))
    assert conn.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0] == 2
    conn.close()
    assert db_coach.state_of(db_coach.path_for(db)) == db_coach.LIVE


def test_restored_old_backup_does_not_overwrite_live_coach_db(tmp_path):
    db = new_legacy_db(tmp_path)
    old = (tmp_path / "backup.db")
    src, dst = sqlite3.connect(db), sqlite3.connect(old)
    src.backup(dst)
    src.close()
    dst.close()
    _migrate(db)
    coach = db_coach.path_for(db)
    _exec(coach, "INSERT INTO chat_messages (role, content, thread_id) VALUES ('user', '새 대화', 1)")
    after = snapshot(coach)
    src, dst = sqlite3.connect(old), sqlite3.connect(db)
    src.backup(dst)   # 옛 running.db 를 되돌려 놓는다
    src.close()
    dst.close()
    with pytest.raises(db_coach.CoachDbNotReady, match="덮어쓰지"):
        _migrate(db)
    assert snapshot(coach) == after and _version(db) == 52
    with pytest.raises(db_coach.CoachDbNotReady):
        db_coach.attach(sqlite3.connect(db))


def test_running_engine_blocks_the_move(tmp_path):
    db = new_legacy_db(tmp_path)
    _exec(db, "UPDATE ai_worker_state SET heartbeat_at=?", (qs.now_iso(),))
    with pytest.raises(db_coach.CoachDbNotReady, match="코치 엔진"):
        _migrate(db)
    assert set(TABLES) <= _main_tables(db)
    _exec(db, "UPDATE ai_worker_state SET heartbeat_at=?", (qs.shift(qs.now_iso(), -60),))
    assert _migrate(db) is True


def test_unknown_legacy_column_is_not_dropped_silently(tmp_path):
    db = new_legacy_db(tmp_path)
    _exec(db, "ALTER TABLE chat_threads ADD COLUMN mystery TEXT")
    with pytest.raises(db_coach.CoachDbNotReady, match="mystery"):
        _migrate(db)
    assert set(TABLES) <= _main_tables(db) and _version(db) == 52


def test_concurrent_migrations_move_once(tmp_path):
    db = new_legacy_db(tmp_path)
    cols, before = legacy_columns(db), snapshot(db)
    errors: list[BaseException] = []

    def run():
        try:
            _migrate(db, timeout=30)
        except BaseException as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=run) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors
    coach = db_coach.path_for(db)
    assert db_coach.state_of(coach) == db_coach.LIVE and snapshot(coach, columns=cols) == before


def test_very_old_chat_table_without_threads(tmp_path):
    db = tmp_path / "running.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE chat_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL,"
                 " content TEXT NOT NULL, chip_id TEXT, ai_model TEXT,"
                 " created_at TEXT NOT NULL DEFAULT (datetime('now')))")
    conn.execute("INSERT INTO chat_messages (role, content) VALUES ('user', '옛 질문')")
    conn.execute("PRAGMA user_version = 10")
    conn.commit()
    create_tables(conn)
    migrate_db(conn)
    conn.close()
    coach = db_coach.connect(db)
    assert tuple(coach.execute("SELECT content, status, thread_id FROM chat_messages").fetchone()) == (
        "옛 질문", "done", None)
    coach.close()


def test_new_folder_gets_live_coach_db(tmp_path):
    db = tmp_path / "running.db"
    conn = sqlite3.connect(db)
    create_tables(conn)
    migrate_db(conn)
    conn.close()
    assert db_coach.state_of(db_coach.path_for(db)) == db_coach.LIVE
    assert not set(TABLES) & _main_tables(db)


def test_missing_coach_db_is_recreated_on_startup_but_never_by_openers(tmp_path):
    db = new_legacy_db(tmp_path)
    _migrate(db)
    coach = db_coach.path_for(db)
    for suffix in ("", "-wal", "-shm"):
        (tmp_path / (coach.name + suffix)).unlink(missing_ok=True)
    with pytest.raises(db_coach.CoachDbNotReady):
        db_coach.attach(sqlite3.connect(db))
    with pytest.raises(db_coach.CoachDbNotReady):
        db_coach.connect(db)
    assert not coach.exists()
    conn = sqlite3.connect(db)
    migrate_db(conn)   # 기동 때의 보정
    conn.close()
    assert db_coach.state_of(coach) == db_coach.LIVE


def test_other_db_names_never_touch_the_live_coach_db(tmp_path):
    assert db_coach.path_for("/x/running.db").name == "coach.db"
    assert db_coach.path_for("/x/preview.db").name == "preview.coach.db"
    assert db_coach.is_coach_path("/x/preview.coach.db") and not db_coach.is_coach_path("/x/running.db")
    live = new_legacy_db(tmp_path)
    _migrate(live)
    before = snapshot(db_coach.path_for(live))
    copy = new_legacy_db(tmp_path, "copy.db")
    _migrate(copy)
    assert snapshot(db_coach.path_for(live)) == before
