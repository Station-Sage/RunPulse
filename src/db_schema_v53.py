"""스키마 v53 — 코치 대화·AI 작업 표 7개를 running.db 에서 coach.db 로 옮긴다 (ADR-085).

순서(중간에 죽어도 다시 부르면 이어진다):
  1. running.db 쓰기 잠금 — 동시 요청·기동은 여기서 줄 선다. 코치 엔진이 살아 있으면 옮기지 않는다.
  2. coach.db 에 복사(id·다음 번호 유지) → 행 수·내용 대조 → "복사됨" 표시와 함께 commit.
  3. 옛 표 이름을 `<이름>_pre_coach` 로, running.db user_version 53 을 한 번에 commit.
  4. coach.db "사용 중".
사용 중인 coach.db 는 덮어쓰지 않는다(옛 running.db 백업을 되돌려 놓은 경우).
"""
from __future__ import annotations

import sqlite3

from src import db_coach, db_coach_schema
from src.ai_worker import queue_store as qs

VERSION = 53


def ensure_v53(conn: sqlite3.Connection) -> bool:
    """coach.db 를 사용 중으로 만든다. conn 은 running.db 연결(열린 쓰기 트랜잭션 없이). 표를 옮겼으면 True.

    이미 끝났으면 읽기만 한다. 메모리 DB(테스트·백테스트)는 같은 연결에 메모리 coach 를 붙인다.
    """
    path = db_coach.databases(conn).get("main") or ""
    if not path:
        return _ensure_memory(conn)
    target = db_coach.path_for(path)
    if not db_coach.legacy_tables(conn) and db_coach.state_of(target) >= db_coach.LIVE:
        return False
    timeout = conn.execute("PRAGMA busy_timeout").fetchone()[0] / 1000
    lock = sqlite3.connect(path, timeout=timeout, isolation_level=None)
    try:
        lock.execute("BEGIN IMMEDIATE")
        try:
            moved = _move_locked(lock, path, target, timeout)
            if lock.execute("PRAGMA user_version").fetchone()[0] < VERSION:
                lock.execute(f"PRAGMA user_version = {VERSION}")
            lock.execute("COMMIT")
        except BaseException:
            lock.execute("ROLLBACK")
            raise
    finally:
        lock.close()
    _mark_live(target, timeout)
    return moved


def _move_locked(lock: sqlite3.Connection, path: str, target, timeout: float) -> bool:
    """running.db 쓰기 잠금을 쥔 채: coach.db 를 채우고 옛 표의 이름을 바꾼다(commit 은 호출자)."""
    legacy = db_coach.legacy_tables(lock)
    state = db_coach.state_of(target)
    if legacy:
        if state >= db_coach.LIVE:
            raise db_coach.CoachDbNotReady(
                "coach.db 가 이미 쓰이는데 running.db 에 옛 표가 있다(옛 백업을 되돌렸나?) — 덮어쓰지 않는다")
        _require_engine_stopped(lock)
    elif state >= db_coach.COPIED:
        return False
    coach = sqlite3.connect(str(target), timeout=timeout, isolation_level=None)
    try:
        coach.execute("PRAGMA journal_mode=WAL")
        if legacy:
            coach.execute("ATTACH DATABASE ? AS src", (path,))   # 읽기만 — 쓰기 잠금은 lock 이 쥐고 있다
        coach.execute("BEGIN")
        try:
            db_coach_schema.create(coach, "main")
            for table in legacy:
                copy_table(coach, table, "src", "main")
            coach.execute(f"PRAGMA user_version = {db_coach.COPIED}")
            coach.execute("COMMIT")
        except BaseException:
            coach.execute("ROLLBACK")
            raise
    finally:
        coach.close()
    for table in legacy:
        lock.execute(f"ALTER TABLE main.{table} RENAME TO {table}{db_coach.LEGACY_SUFFIX}")
    return bool(legacy)


def _ensure_memory(conn: sqlite3.Connection) -> bool:
    if db_coach.ALIAS not in db_coach.databases(conn):
        conn.execute(f"ATTACH DATABASE ':memory:' AS {db_coach.ALIAS}")
    legacy = db_coach.legacy_tables(conn)
    db_coach_schema.create(conn, db_coach.ALIAS)
    for table in legacy:
        copy_table(conn, table, "main", db_coach.ALIAS)
        conn.execute(f"ALTER TABLE main.{table} RENAME TO {table}{db_coach.LEGACY_SUFFIX}")
    conn.execute(f"PRAGMA {db_coach.ALIAS}.user_version = {db_coach.LIVE}")
    conn.commit()
    return bool(legacy)


def _mark_live(target, timeout: float) -> None:
    coach = sqlite3.connect(str(target), timeout=timeout)
    try:
        if coach.execute("PRAGMA user_version").fetchone()[0] == db_coach.COPIED:
            coach.execute(f"PRAGMA user_version = {db_coach.LIVE}")
            coach.commit()
    finally:
        coach.close()


def _require_engine_stopped(conn: sqlite3.Connection) -> None:
    """옮기는 동안 코치 엔진이 옛 표를 쓰면 안 된다 — 하트비트가 신선하면 옮기지 않는다."""
    if not columns(conn, "main", "ai_worker_state"):
        return
    cutoff = qs.shift(qs.now_iso(), -qs.HEARTBEAT_FRESH_SEC)
    if conn.execute("SELECT 1 FROM main.ai_worker_state WHERE heartbeat_at >= ? LIMIT 1", (cutoff,)).fetchone():
        raise db_coach.CoachDbNotReady("코치 엔진이 켜져 있다 — 끈 뒤에 옮긴다")


def columns(conn: sqlite3.Connection, schema: str, table: str) -> list[str]:
    return [r[1] for r in conn.execute(f"PRAGMA {schema}.table_info({table})").fetchall()]


def copy_table(conn: sqlite3.Connection, table: str, src: str, dst: str) -> None:
    """src.table 의 내용으로 dst.table 을 채우고 행 수·내용을 대조한다. AUTOINCREMENT 의 다음 번호도 옮긴다."""
    cols = columns(conn, src, table)
    unknown = sorted(set(cols) - set(columns(conn, dst, table)))
    if unknown:
        raise db_coach.CoachDbNotReady(f"{table}: 받는 쪽에 없는 열 {unknown} — 옮기지 않는다")
    names = ", ".join(cols)
    conn.execute(f"DELETE FROM {dst}.{table}")
    conn.execute(f"INSERT INTO {dst}.{table} ({names}) SELECT {names} FROM {src}.{table}")
    want, got = (conn.execute(f"SELECT COUNT(*) FROM {s}.{table}").fetchone()[0] for s in (src, dst))
    missing = conn.execute(f"SELECT COUNT(*) FROM (SELECT {names} FROM {src}.{table}"
                           f" EXCEPT SELECT {names} FROM {dst}.{table})").fetchone()[0]
    if want != got or missing:
        raise db_coach.CoachDbNotReady(f"{table}: 복사 대조 실패(원본 {want}행, 사본 {got}행, 다른 행 {missing})")
    if table in db_coach_schema.AUTOINCREMENT_TABLES:
        _copy_sequence(conn, table, src, dst)


def _copy_sequence(conn: sqlite3.Connection, table: str, src: str, dst: str) -> None:
    if not columns(conn, src, "sqlite_sequence"):
        return
    row = conn.execute(f"SELECT seq FROM {src}.sqlite_sequence WHERE name = ?", (table,)).fetchone()
    if row is None:
        return
    top = conn.execute(f"SELECT COALESCE(MAX(id), 0) FROM {dst}.{table}").fetchone()[0]
    conn.execute(f"DELETE FROM {dst}.sqlite_sequence WHERE name = ?", (table,))
    conn.execute(f"INSERT INTO {dst}.sqlite_sequence(name, seq) VALUES (?, ?)", (table, max(row[0], top)))
