"""coach.db — 코치 대화·AI 작업 기록을 담는 사용자별 DB. running.db 옆에 두고 붙이거나(앱) 직접 연다(큐·코치 엔진).

running.db 는 동기화·재계산이 오래 잠그므로 코치가 쓰는 표를 나눈다(ADR-085).
- 앱: running.db 연결에 `attach()` — 표 이름 그대로 조회한다. 그래서 running.db 에는 같은 이름의 표가 없어야 한다.
- AI 작업 큐·코치 엔진: `connect()` — coach.db 만 연다. 파일을 새로 만들지 않는다.
- 이전(`db_schema_v53`)이 끝나기 전에는 어느 쪽도 열지 않는다(두 파일에 나눠 쓰지 않게).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from src.db_coach_schema import TABLES

ALIAS = "coach"
# coach.db 의 PRAGMA user_version
COPIED = 1                    # 옛 표를 복사함 — running.db 의 이름 바꾸기를 기다리는 중
LIVE = 2                      # 사용 중(이상의 값은 coach.db 구조 판)
LEGACY_SUFFIX = "_pre_coach"  # running.db 에 남겨 두는 옛 표


class CoachDbNotReady(sqlite3.OperationalError):
    """coach.db 가 없거나 이전이 끝나지 않았다."""


def path_for(running_path) -> Path:
    """running.db 옆의 coach.db. 다른 이름의 DB(사본·합성)는 `<이름>.coach.db` — 운영 파일에 닿지 않게."""
    p = Path(str(running_path))
    return p.with_name("coach.db" if p.name == "running.db" else f"{p.stem}.coach.db")


def is_coach_path(path) -> bool:
    name = Path(str(path)).name
    return name == "coach.db" or name.endswith(".coach.db")


def databases(conn: sqlite3.Connection) -> dict[str, str]:
    """연결에 열린 DB 이름 → 파일 경로(메모리는 '')."""
    return {r[1]: r[2] for r in conn.execute("PRAGMA database_list").fetchall()}


def legacy_tables(conn: sqlite3.Connection) -> list[str]:
    """running.db(main) 에 원래 이름으로 남아 있는 코치 표 — 있으면 이전 전이다."""
    marks = ",".join("?" for _ in TABLES)
    rows = conn.execute(f"SELECT name FROM main.sqlite_master WHERE type='table' AND name IN ({marks})", TABLES)
    found = {r[0] for r in rows.fetchall()}
    return [t for t in TABLES if t in found]


def attach(conn: sqlite3.Connection, *, read_only: bool = False) -> sqlite3.Connection:
    """running.db 연결에 coach.db 를 붙인다. 이미 붙었거나 coach.db 를 직접 연 연결이면 그대로 둔다.

    붙인 DB 는 연결의 읽기 전용(mode=ro)을 물려받지 않는다 — 읽기만 하려면 read_only(uri=True 로 연 연결만).
    """
    dbs = databases(conn)
    if ALIAS in dbs:
        return conn
    main = dbs.get("main") or ""
    if main and is_coach_path(main):
        return conn
    if not main:
        raise CoachDbNotReady("coach.db 가 붙지 않은 메모리 DB")
    left = legacy_tables(conn)
    if left:
        raise CoachDbNotReady(f"대화 저장소 이전 전: running.db 에 {left[0]} 가 남아 있다")
    target = path_for(main)
    if not target.is_file():
        raise CoachDbNotReady("coach.db 가 없다")
    source = f"{target.resolve().as_uri()}?mode=ro" if read_only else str(target)
    conn.execute(f"ATTACH DATABASE ? AS {ALIAS}", (source,))
    try:
        state = conn.execute(f"PRAGMA {ALIAS}.user_version").fetchone()[0]
        if state == COPIED:   # 옛 표가 없으니 이름 바꾸기까지 끝났다 — 표시만 빠진 채 멈췄던 것
            if not read_only:
                conn.execute(f"PRAGMA {ALIAS}.user_version = {LIVE}")
        elif state < LIVE:
            raise CoachDbNotReady("coach.db 이전이 끝나지 않았다")
    except sqlite3.Error:
        _detach_quietly(conn)
        raise
    return conn


def _detach_quietly(conn: sqlite3.Connection) -> None:
    try:
        conn.execute(f"DETACH DATABASE {ALIAS}")
    except sqlite3.Error:   # 호출자의 트랜잭션이 이미 읽었으면 떼지 못한다 — 연결을 닫을 때 풀린다
        pass


def state_of(path) -> int:
    """coach.db 의 user_version. 파일이 없으면 -1. 파일을 만들지 않는다."""
    p = Path(str(path))
    if not p.is_file():
        return -1
    conn = sqlite3.connect(f"{p.resolve().as_uri()}?mode=ro", uri=True)
    try:
        return conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()


def connect(db_path, timeout: float = 5.0) -> sqlite3.Connection:
    """coach.db 만 여는 연결(autocommit). running.db 경로를 줘도 된다. 없거나 이전 전이면 CoachDbNotReady."""
    target = Path(str(db_path))
    if not is_coach_path(target):
        target = path_for(target)
    if not target.is_file():
        raise CoachDbNotReady("coach.db 가 없다")
    conn = sqlite3.connect(f"{target.resolve().as_uri()}?mode=rw", uri=True, timeout=timeout, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute(f"PRAGMA busy_timeout={int(timeout * 1000)}")
        if conn.execute("PRAGMA user_version").fetchone()[0] < LIVE:
            raise CoachDbNotReady("coach.db 이전이 끝나지 않았다")
    except sqlite3.Error:
        conn.close()
        raise
    return conn
