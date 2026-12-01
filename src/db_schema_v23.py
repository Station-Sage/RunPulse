"""스키마 v23 — Coach 엔진 투명성(30-coach-chat design §4.3·§6.2).

chat_messages.status / engine_json / as_of / sent_scope_json — 답변을 만든 엔진·전송 범위 기록(규칙 답변의 sent_scope는 NULL).
coach_consent — LLM 전송 동의(계정당 1행): provider·범위 토글(메모 제외/도구 조회/대체 provider).

v53 부터 표 정의는 `db_coach_schema`(coach.db)다. 여기는 옛 running.db 에 남은 표만 옮기기 전에 보강한다.
"""
from __future__ import annotations

import sqlite3

_MESSAGE_COLUMNS = {
    "status": "TEXT DEFAULT 'done'",
    "engine_json": "TEXT",
    "as_of": "TEXT",
    "sent_scope_json": "TEXT",
}


def ensure_v23(conn: sqlite3.Connection) -> None:
    """running.db 에 남은 chat_messages 의 엔진 컬럼 보장. 멱등."""
    cols = {r[1] for r in conn.execute("PRAGMA main.table_info(chat_messages)").fetchall()}
    if not cols:
        return
    for name, decl in _MESSAGE_COLUMNS.items():
        if name not in cols:
            conn.execute(f"ALTER TABLE main.chat_messages ADD COLUMN {name} {decl}")
