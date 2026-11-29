"""daily_wellness 값의 항목별 출처(provider) 기록·조회 — daily_wellness_source (v52, ADR-073).

불변식: 출처는 값이 실제로 쓰인 그 트랜잭션에서만 기록한다. 기존 값이 유지되면 출처도 그대로다.
provider 를 모르는 쓰기는 옛 출처를 지운다('출처 미상'). 값 비교로 출처를 추정하지 않는다.
테이블이 아직 없는 DB(마이그레이션 전)에서는 기록·조회 모두 아무 일도 하지 않는다.
"""
from __future__ import annotations

import sqlite3
from collections.abc import Iterable

TABLE = "daily_wellness_source"


def _has_table(conn: sqlite3.Connection) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABLE,)).fetchone() is not None


def record(conn: sqlite3.Connection, day: str, columns: Iterable[str], provider: str | None) -> None:
    """방금 쓴 columns 의 출처를 provider 로 바꾼다(None 이면 삭제)."""
    cols = [c for c in columns if c != "date"]
    if not cols or not _has_table(conn):
        return
    if provider is None:
        conn.executemany(f"DELETE FROM {TABLE} WHERE date = ? AND column_name = ?", [(day, c) for c in cols])
        return
    conn.executemany(
        f"INSERT INTO {TABLE} (date, column_name, provider) VALUES (?, ?, ?) "
        "ON CONFLICT(date, column_name) DO UPDATE SET provider = excluded.provider, updated_at = datetime('now')",
        [(day, c, provider) for c in cols])


def providers_for(conn: sqlite3.Connection, day: str) -> dict[str, str]:
    """그 날짜의 {컬럼명: provider}. 기록이 없는 컬럼은 키가 없다."""
    if not _has_table(conn):
        return {}
    return {r[0]: r[1] for r in conn.execute(
        f"SELECT column_name, provider FROM {TABLE} WHERE date = ?", (day,))}


def fill_if_null(conn: sqlite3.Connection, day: str, column: str, value, provider: str) -> bool:
    """기존 행의 column 이 비어 있을 때만 채우고 출처를 남긴다(행이 없으면 만들지 않는다). column 은 코드 상수."""
    cur = conn.execute(
        f"UPDATE daily_wellness SET {column} = ?, updated_at = datetime('now') "  # noqa: S608
        f"WHERE date = ? AND {column} IS NULL", (value, day))
    if cur.rowcount:
        record(conn, day, [column], provider)
    return bool(cur.rowcount)
