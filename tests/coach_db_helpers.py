"""coach.db 를 쓰는 테스트의 공통 준비."""
import sqlite3
from pathlib import Path

from src import db_coach
from src.db_setup import create_tables, migrate_db


def attach_empty_memory(conn: sqlite3.Connection) -> sqlite3.Connection:
    """표를 직접 만드는 메모리 DB 단위 테스트용 — 빈 coach 를 붙여 attach() 가 지나가게 한다(표는 main 에서 읽힌다)."""
    conn.execute("ATTACH DATABASE ':memory:' AS coach")
    return conn


def open_attached(path) -> sqlite3.Connection:
    """running.db 를 열고 옆의 coach.db 를 붙인 연결."""
    return db_coach.attach(sqlite3.connect(str(path)))


def new_running_db(folder, name: str = "running.db") -> Path:
    """folder 에 스키마를 갖춘 running.db 와 옆의 coach.db 를 만든다."""
    path = Path(folder) / name
    conn = sqlite3.connect(path)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        create_tables(conn)
        migrate_db(conn)
    finally:
        conn.close()
    return path
