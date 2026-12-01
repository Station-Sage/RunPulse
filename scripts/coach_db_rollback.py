"""대화 저장소 분리(ADR-085, 판 53)를 되돌린다 — coach.db 의 내용을 running.db 의 원래 표로 옮긴다.

**앱(웹)과 코치 엔진을 끈 뒤에** 실행한다. 표준 라이브러리만 쓰고 앱 코드를 불러오지 않는다(코드를 되돌리기 전후 아무 때나).

    python3 scripts/coach_db_rollback.py <사용자 폴더>/running.db            # 확인만
    python3 scripts/coach_db_rollback.py <사용자 폴더>/running.db --apply    # 되돌리기

- `<표>_pre_coach` 를 coach.db 내용(이전 뒤에 생긴 대화 포함)으로 다시 채워 원래 이름으로 바꾸고 판을 52 로 돌린다.
- 옛 표에 없는 열(작업↔답 연결 등)은 버린다.
- coach.db 는 지우지 않고 "사용 안 함"(user_version 0)으로 표시한다 — 다시 올리면 running.db 내용으로 덮어 새로 채운다.
"""
from __future__ import annotations

import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TABLES = ("chat_threads", "chat_messages", "coach_consent", "ai_jobs", "ai_sessions", "ai_worker_state",
          "ai_outputs")
SUFFIX = "_pre_coach"
OLD_VERSION = 52
NEW_VERSION = 53


class RollbackError(RuntimeError):
    pass


def _columns(conn: sqlite3.Connection, schema: str, table: str) -> list[str]:
    return [r[1] for r in conn.execute(f"PRAGMA {schema}.table_info({table})").fetchall()]


def _count(conn: sqlite3.Connection, schema: str, table: str) -> int:
    return conn.execute(f"SELECT COUNT(*) FROM {schema}.{table}").fetchone()[0]


def _engine_alive(conn: sqlite3.Connection, now: datetime) -> bool:
    cutoff = (now - timedelta(seconds=20)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return conn.execute("SELECT 1 FROM coach.ai_worker_state WHERE heartbeat_at >= ? LIMIT 1",
                        (cutoff,)).fetchone() is not None


def _restore(conn: sqlite3.Connection, table: str) -> int:
    old = table + SUFFIX
    names = ", ".join(c for c in _columns(conn, "main", old) if c in set(_columns(conn, "coach", table)))
    conn.execute(f"DELETE FROM main.{old}")
    conn.execute(f"INSERT INTO main.{old} ({names}) SELECT {names} FROM coach.{table}")
    if _count(conn, "main", old) != _count(conn, "coach", table):
        raise RollbackError(f"{table}: 행 수가 다르다")
    if table in ("chat_threads", "chat_messages"):   # 지운 id 를 다시 쓰지 않게 다음 번호를 맞춘다
        row = conn.execute("SELECT seq FROM coach.sqlite_sequence WHERE name = ?", (table,)).fetchone()
        top = conn.execute(f"SELECT COALESCE(MAX(id), 0) FROM main.{old}").fetchone()[0]
        conn.execute("DELETE FROM main.sqlite_sequence WHERE name IN (?, ?)", (table, old))
        conn.execute("INSERT INTO main.sqlite_sequence(name, seq) VALUES (?, ?)",
                     (old, max(row[0] if row else 0, top)))
    conn.execute(f"ALTER TABLE main.{old} RENAME TO {table}")
    return _count(conn, "main", table)


def rollback(running: Path, *, apply: bool = False, now: datetime | None = None) -> dict[str, int]:
    """표별 되돌릴(되돌린) 행 수. 조건이 맞지 않으면 RollbackError(아무것도 바꾸지 않는다)."""
    coach = running.with_name("coach.db" if running.name == "running.db" else f"{running.stem}.coach.db")
    if not running.is_file() or not coach.is_file():
        raise RollbackError("running.db 또는 coach.db 가 없다")
    conn = sqlite3.connect(str(running), timeout=10, isolation_level=None)
    try:
        conn.execute("ATTACH DATABASE ? AS coach", (str(coach),))
        version = conn.execute("PRAGMA main.user_version").fetchone()[0]
        if version != NEW_VERSION:
            raise RollbackError(f"running.db 판이 {NEW_VERSION} 이 아니다({version})")
        for table in TABLES:
            if not _columns(conn, "main", table + SUFFIX) or _columns(conn, "main", table):
                raise RollbackError(f"{table}: 옛 표({table}{SUFFIX})가 없거나 원래 이름의 표가 이미 있다")
        if _engine_alive(conn, now or datetime.now(timezone.utc)):
            raise RollbackError("코치 엔진이 켜져 있다 — 끄고 20초 뒤에 다시 실행한다")
        if not apply:
            return {t: _count(conn, "coach", t) for t in TABLES}
        # 두 파일은 한 번에 묶이지 않는다. "사용 안 함"을 먼저 저장한다 — 뒤가 실패해도 다시 실행하면 되고,
        # 앱을 그대로 다시 켜면 coach.db 의 내용을 지우지 않고 다시 사용 중이 된다.
        conn.execute("PRAGMA coach.user_version = 0")
        conn.execute("BEGIN IMMEDIATE")   # 다른 프로세스가 쓰고 있으면 여기서 실패한다
        try:
            done = {t: _restore(conn, t) for t in TABLES}
            conn.execute(f"PRAGMA main.user_version = {OLD_VERSION}")
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        return done
    finally:
        conn.close()


def main(argv: list[str]) -> int:
    args = [a for a in argv if a != "--apply"]
    if len(args) != 1:
        print(__doc__)
        return 2
    apply = "--apply" in argv
    try:
        rows = rollback(Path(args[0]), apply=apply)
    except (RollbackError, sqlite3.Error) as e:
        print(f"되돌리지 않았다: {e}", file=sys.stderr)
        return 1
    print("되돌림" if apply else "확인만(--apply 로 실행)", " ".join(f"{t}={n}" for t, n in rows.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
