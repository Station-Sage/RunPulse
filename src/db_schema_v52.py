"""스키마 v52 — daily_wellness_source: 웰니스 코어 값의 항목별 출처 (ADR-073).

(date, column_name) 당 provider 하나. 행이 없으면 '출처 미상'. 가산, 멱등.
"""
from __future__ import annotations

import sqlite3


def ensure_v52(conn: sqlite3.Connection) -> None:
    conn.execute(
        """CREATE TABLE IF NOT EXISTS daily_wellness_source (
            date        TEXT NOT NULL,
            column_name TEXT NOT NULL,
            provider    TEXT NOT NULL,
            updated_at  TEXT DEFAULT (datetime('now')),
            PRIMARY KEY (date, column_name)
        )""")
