"""chat_messages 행 → API 메시지 dict·끝난 답의 이벤트 — evidence·engine·sent_scope·followups 파싱, 진행 중이면 저장된 작업 상태."""
from __future__ import annotations

import json
import sqlite3

from src import db_coach
from src.ai import queue_state
from src.ai_worker import queue_store as qs

PENDING_STATUSES = ("pending", "working")
CHUNK_CHARS = 40

_MESSAGE_COLUMNS = ("id, role, content, ai_model, evidence_json, created_at, status,"
                    " engine_json, as_of, sent_scope_json, thread_id, chip_id,"
                    " client_msg_id, parent_message_id, followups_json")


def asked_chips(conn: sqlite3.Connection, thread_id: int) -> set[str]:
    return {r[0] for r in conn.execute(
        "SELECT chip_id FROM chat_messages WHERE thread_id = ? AND role = 'user' AND chip_id IS NOT NULL",
        (thread_id,))}


def _followup_views(raw_engine: str | None, asked: set[str], followups_json: str | None = None) -> list[dict]:
    """서버가 제공한 후속 칩(chip_id) 중 이미 물어본 것을 뺀 최대 3개 — 프런트는 이 목록만 그린다.

    followups_json(v24 컬럼)이 우선이고, 없으면 옛 방식대로 engine_json["followups"]를 쓴다.
    """
    from src.ai.coach_rule_types import chip_view
    from src.services.coach_engine_health import parse_engine
    try:
        ids = json.loads(followups_json) if followups_json else None
    except Exception:
        ids = None
    if ids is None:
        ids = (parse_engine(raw_engine) or {}).get("followups") or []
    return [chip_view(c) for c in ids if c not in asked][:3]


def message_view(conn: sqlite3.Connection, row: sqlite3.Row, asked: set[str] | None = None) -> dict:
    """chat_messages 행 → API 메시지 dict. 진행 중인 답에는 stream_url 과, AI 작업이 있으면 progress 를 붙인다."""
    from src.services.coach_engine_health import message_engine_view, parse_engine
    from src.services.coach_evidence import view_evidence
    msg = dict(row)
    raw = msg.pop("evidence_json", None)
    try:
        msg["evidence"] = json.loads(raw) if raw else []
    except Exception:
        msg["evidence"] = []
    engine_json = msg.pop("engine_json", None)
    followups_json = msg.pop("followups_json", None)
    msg["followups"] = (_followup_views(engine_json, asked if asked is not None else asked_chips(
        conn, msg["thread_id"]), followups_json) if msg["role"] == "assistant" else [])
    scope_raw = msg.pop("sent_scope_json", None)
    try:
        msg["sent_scope"] = json.loads(scope_raw) if scope_raw else None
    except Exception:
        msg["sent_scope"] = None
    if msg["role"] == "assistant":
        msg["engine"] = message_engine_view(engine_json, msg.get("ai_model"), msg.get("status"))
        msg["during_recompute"] = bool((parse_engine(engine_json) or {}).get("during_recompute"))
        view_evidence(conn, msg)
        if msg.get("status") in PENDING_STATUSES:
            msg["stream_url"] = f"/api/v1/coach/messages/{msg['id']}/stream"
            progress = queue_state.describe(conn, qs.job_for_message(conn, msg["id"]))
            if progress:
                msg["progress"] = progress
    return msg


def row_view(conn: sqlite3.Connection, message_id: int) -> dict:
    conn.row_factory = sqlite3.Row
    row = conn.execute(f"SELECT {_MESSAGE_COLUMNS} FROM chat_messages WHERE id = ?", (message_id,)).fetchone()
    return message_view(conn, row)


def _engine_record(conn: sqlite3.Connection, message_id: int) -> tuple[str | None, list[dict]]:
    from src.services.coach_engine_health import parse_engine
    db_coach.attach(conn)
    row = conn.execute("SELECT engine_json FROM chat_messages WHERE id = ?", (message_id,)).fetchone()
    eng = parse_engine(row[0] if row else None) or {}
    out = [{"provider": a.get("provider"), "model": a.get("model"),
            "status": "ok" if a.get("ok") else (a.get("reason") or "failed"), "ms": a.get("latency_ms")}
           for a in eng.get("attempts") or []]
    return eng.get("fallback_reason"), out


def replay_events(conn: sqlite3.Connection, message_id: int) -> list[tuple[str, dict]]:
    """완료된 assistant 행 → delta·evidence·done(+fallback이면 앞에 error) 이벤트 목록(stage 제외)."""
    db_coach.attach(conn)
    if conn.execute("SELECT 1 FROM chat_messages WHERE id = ?", (message_id,)).fetchone() is None:
        return []
    view = row_view(conn, message_id)
    status = view["status"]
    if status == "error":
        reason, attempts = _engine_record(conn, message_id)
        return [("error", {"status": "error", "reason": reason or "internal", "attempts": attempts})]
    out: list[tuple[str, dict]] = []
    if status == "fallback":
        reason, attempts = _engine_record(conn, message_id)
        out.append(("error", {"status": "fallback", "reason": reason, "attempts": attempts}))
    text = view["content"] or ""
    out += [("delta", {"text": text[i:i + CHUNK_CHARS]}) for i in range(0, len(text), CHUNK_CHARS)]
    if view["evidence"]:
        out.append(("evidence", view["evidence"]))
    engine = view["engine"]
    out.append(("done", {
        "status": status,
        "engine": {"provider": engine.get("provider"), "model": engine.get("model"), "label": engine.get("label"),
                   "tool_calls": 0},
        "as_of": {"basis": "generated", "at": view.get("as_of")},
        "followups": view["followups"],
    }))
    return out
