"""Phase 7 서비스 레이어 - Coach 스레드 CRUD + AI 호출 래핑.

첫 번째 인자는 sqlite3.Connection. 반환값은 dict/list (snake_case 키).
읽기 전용이 아니다 — Coach는 대화를 저장해야 하므로 D5의 다른 서비스와 달리 쓰기를
포함한다(07-migration-roadmap.md가 명시한 예외, save_checkin과 동일 취급).

답 생성·저장은 coach_reply, 메시지 → API 모양은 coach_view, 스레드 목록·제목(규칙 기반)은 coach_threads(재수출).
AI 는 coach_consent 동의가 없으면 부르지 않는다. 표는 coach.db(ADR-085).

설계 문서: v0.3/data/phase-7-ui-renewal/06-data-layer-extensions.md (D5), 03e-coach.md
"""
from __future__ import annotations

import sqlite3

from src import db_coach
from src.services.coach_reply import generate_reply  # noqa: F401 (재수출)
from src.services.coach_threads import derive_title, list_threads, list_threads_page  # noqa: F401
from src.services.coach_view import _MESSAGE_COLUMNS, PENDING_STATUSES, asked_chips, message_view, row_view  # noqa: F401

# 목록·제목은 coach_threads 로 분리(C-05·C-11·C-16) — 기존 호출부 호환을 위해 재수출
_derive_title = derive_title


def get_thread(conn: sqlite3.Connection, thread_id: int) -> dict | None:
    """스레드 상세 + 전체 메시지 목록. 스레드 없으면 None."""
    db_coach.attach(conn)
    conn.row_factory = sqlite3.Row
    thread = conn.execute(
        "SELECT id, title, created_at, updated_at, context_kind, context_ref FROM chat_threads WHERE id = ?",
        (thread_id,),
    ).fetchone()
    if not thread:
        return None
    view = dict(thread)
    kind, ref = view.pop("context_kind"), view.pop("context_ref")
    view["context"] = {"kind": kind, "ref": ref} if kind else None
    messages = conn.execute(
        f"SELECT {_MESSAGE_COLUMNS} FROM chat_messages m WHERE thread_id = ? AND NOT ("
        " role = 'assistant' AND EXISTS (SELECT 1 FROM chat_messages c WHERE c.parent_message_id = m.id"
        " AND c.role = 'assistant' AND c.status NOT IN ('error', 'cancelled'))) ORDER BY id",
        (thread_id,),
    ).fetchall()
    asked = asked_chips(conn, thread_id)
    return {"thread": view, "messages": [message_view(conn, m, asked) for m in messages]}


def _resolve_text(message: str | None, chip_id: str | None) -> str:
    """칩을 누르면 본문이 없어도 칩 문구가 사용자 말풍선이 된다."""
    from src.ai.coach_rule_types import CHIP_TEXT
    return (message or "").strip() or CHIP_TEXT.get(chip_id or "", "")


def _insert_user(conn: sqlite3.Connection, thread_id: int, text: str, chip_id: str | None,
                 client_msg_id: str | None = None) -> int:
    mid = conn.execute(
        "INSERT INTO chat_messages (role, content, thread_id, chip_id, client_msg_id) VALUES ('user', ?, ?, ?, ?)",
        (text, thread_id, chip_id, client_msg_id)).lastrowid
    conn.commit()
    return mid


def _insert_pending(conn: sqlite3.Connection, thread_id: int, parent_id: int | None = None) -> int:
    """비어 있는 assistant 행(status=pending) — 답변이 만들어지면 _store_reply가 채운다."""
    mid = conn.execute(
        "INSERT INTO chat_messages (role, content, thread_id, status, parent_message_id)"
        " VALUES ('assistant', '', ?, 'pending', ?)", (thread_id, parent_id)).lastrowid
    conn.commit()
    return mid


def _existing_send(conn: sqlite3.Connection, thread_id: int, client_msg_id: str | None) -> dict | None:
    """같은 client_msg_id로 이미 보낸 메시지가 있으면 그 사용자·assistant 행을 돌려준다(재전송 멱등)."""
    if not client_msg_id:
        return None
    row = conn.execute("SELECT id FROM chat_messages WHERE thread_id = ? AND client_msg_id = ?",
                       (thread_id, client_msg_id)).fetchone()
    if not row:
        return None
    reply = conn.execute("SELECT id FROM chat_messages WHERE thread_id = ? AND role = 'assistant'"
                         " AND parent_message_id = ? ORDER BY id LIMIT 1", (thread_id, row[0])).fetchone()
    return {"user_message": row_view(conn, row[0]),
            "assistant_message": row_view(conn, reply[0]) if reply else None, "created": False}


def _send(conn: sqlite3.Connection, thread_id: int, text: str, chip_id: str | None,
          client_msg_id: str | None) -> dict:
    uid = _insert_user(conn, thread_id, text, chip_id, client_msg_id)
    aid = _insert_pending(conn, thread_id, uid)
    conn.execute("UPDATE chat_threads SET updated_at = datetime('now') WHERE id = ?", (thread_id,))
    conn.commit()
    return {"user_message": row_view(conn, uid), "assistant_message": row_view(conn, aid), "created": True}


def create_thread(conn: sqlite3.Connection, initial_message: str | None, config: dict | None = None,
                  chip_id: str | None = None, client_msg_id: str | None = None,
                  context: dict | None = None) -> dict:
    """새 스레드 + 첫 사용자 메시지 + pending assistant 행을 즉시 만든다(답변 생성은 generate_reply).

    client_msg_id가 이미 있으면(새 스레드의 첫 메시지 재전송) 새로 만들지 않고 기존 행을 돌려준다.
    """
    db_coach.attach(conn)
    text = _resolve_text(initial_message, chip_id)
    if client_msg_id:
        dup = conn.execute("SELECT thread_id FROM chat_messages WHERE client_msg_id = ? AND role = 'user'"
                           " ORDER BY id LIMIT 1", (client_msg_id,)).fetchone()
        if dup:
            found = _existing_send(conn, dup[0], client_msg_id)
            return {"thread": _thread_view(conn, dup[0]), **found}
    title = _derive_title(text)
    ctx = context or {}
    thread_id = conn.execute(
        "INSERT INTO chat_threads (title, context_kind, context_ref) VALUES (?, ?, ?)",
        (title, ctx.get("kind"), ctx.get("ref"))).lastrowid
    conn.commit()
    return {"thread": _thread_view(conn, thread_id), **_send(conn, thread_id, text, chip_id, client_msg_id)}


def _thread_view(conn: sqlite3.Connection, thread_id: int) -> dict:
    row = conn.execute("SELECT title, context_kind, context_ref FROM chat_threads WHERE id = ?",
                       (thread_id,)).fetchone()
    ctx = {"kind": row[1], "ref": row[2]} if row and row[1] else None
    return {"id": thread_id, "title": row[0] if row else None, "context": ctx}


def add_message(
    conn: sqlite3.Connection, thread_id: int, content: str | None, config: dict | None = None,
    chip_id: str | None = None, client_msg_id: str | None = None,
) -> dict:
    """기존 스레드에 사용자 메시지 + pending assistant 행을 즉시 추가한다(답변 생성은 generate_reply)."""
    db_coach.attach(conn)
    dup = _existing_send(conn, thread_id, client_msg_id)
    if dup:
        return dup
    return _send(conn, thread_id, _resolve_text(content, chip_id), chip_id, client_msg_id)


def get_message(conn: sqlite3.Connection, message_id: int) -> dict | None:
    """메시지 한 건의 API 뷰(폴링·스트림 복원용). 없으면 None."""
    db_coach.attach(conn)
    if conn.execute("SELECT 1 FROM chat_messages WHERE id = ?", (message_id,)).fetchone() is None:
        return None
    return row_view(conn, message_id)


def regenerate(conn: sqlite3.Connection, thread_id: int, message_id: int,
               config: dict | None = None) -> dict | None:
    """assistant 메시지를 다시 생성한다 — 새 pending 행(parent=기존 답변)을 만들어 돌려준다(design §7.2).

    기존 행은 보존하고(실패·중단 답변 포함), get_thread는 성공한 후속 행이 있으면 부모를 숨긴다.
    대상이 없으면 None.
    """
    db_coach.attach(conn)
    row = conn.execute(
        "SELECT id FROM chat_messages WHERE id = ? AND thread_id = ? AND role = 'assistant'",
        (message_id, thread_id),
    ).fetchone()
    if not row:
        return None
    prev = conn.execute(
        "SELECT content, chip_id FROM chat_messages WHERE thread_id = ? AND id < ? AND role = 'user'"
        " ORDER BY id DESC LIMIT 1", (thread_id, message_id),
    ).fetchone()
    if not prev:
        return None
    return row_view(conn, _insert_pending(conn, thread_id, message_id))
