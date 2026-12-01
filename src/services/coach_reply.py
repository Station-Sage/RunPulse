"""pending 답 하나를 만들어 저장한다 — 엔진 호출, 보낸 AI 작업 이어 받기, 중단·실패·재계산 표시 (ADR-085)."""
from __future__ import annotations

import json
import logging
import sqlite3
from datetime import date

from src import db_coach
from src.ai_worker import queue_store as qs
from src.ai_worker.job_io import retry_locked
from src.metrics import recompute_flag
from src.services.coach_view import row_view

log = logging.getLogger(__name__)

STORE_RETRY_SEC = 60.0


def _generate(conn: sqlite3.Connection, thread_id: int, user_text: str, config: dict | None,
              chip_id: str | None, on_event, cancelled, retire: str | None, job: dict):
    """동의 저장소의 설정으로 엔진을 호출한다 — 동의가 없으면 외부 호출 0회(design §4.3)."""
    from src.ai import chat_engine
    from src.services.coach_consent import get_consent
    return chat_engine.chat_result(conn, user_text, config=config, chip_id=chip_id, thread_id=thread_id,
                                   consent=get_consent(conn), require_consent=True, on_event=on_event,
                                   cancelled=cancelled, rule_on_failure=False, job=job,
                                   **({"retire": retire} if retire else {}))


def _store_reply(conn: sqlite3.Connection, thread_id: int, result, message_id: int, status: str,
                 during_recompute: bool) -> None:
    """pending assistant 행(message_id)을 끝난 답으로 채운다."""
    from src.services.coach_evidence import build_answer_evidence
    evidence = result.evidence or (build_answer_evidence(
        conn, result.text, llm=result.engine.status == "ok", as_of=result.as_of or date.today().isoformat())
        if result.text else None)
    engine = {**result.engine_dict(), "followups": list(result.followups)}
    if during_recompute and result.text:
        engine["during_recompute"] = True
    conn.execute(
        "UPDATE chat_messages SET content=?, ai_model=?, evidence_json=?, status=?, engine_json=?,"
        " as_of=?, sent_scope_json=?, followups_json=?, created_at=datetime('now') WHERE id = ?",
        (result.text, result.engine.provider, json.dumps(evidence, ensure_ascii=False) if evidence else None,
         status, json.dumps(engine, ensure_ascii=False), result.as_of,
         json.dumps(result.sent_scope, ensure_ascii=False) if result.sent_scope is not None else None,
         json.dumps(list(result.followups)), message_id),
    )
    conn.execute("UPDATE chat_threads SET updated_at = datetime('now') WHERE id = ?", (thread_id,))
    conn.commit()


def _store_crash(conn: sqlite3.Connection, message_id: int) -> None:
    conn.execute("UPDATE chat_messages SET status = 'error', content = '', engine_json = ? WHERE id = ?",
                 (json.dumps({"status": "error", "fallback_reason": "internal"}), message_id))
    conn.commit()


def generate_reply(conn: sqlite3.Connection, thread_id: int, assistant_id: int, user_text: str,
                   config: dict | None = None, chip_id: str | None = None, on_event=None,
                   cancelled=None) -> dict:
    """pending assistant 행의 답변을 동기적으로 생성·저장한다. status: done | fallback | cancelled | error.

    이 답의 AI 작업이 이미 있으면(앱이 다시 뜬 뒤) 질문을 다시 보내지 않고 그 작업을 이어 받는다.
    """
    from src.ai import provider_claude_queue as pcq
    from src.ai.chat_engine_result import ChatResult, engine_for_stopped
    from src.ai.llm_budget import uid_from_db
    db_coach.attach(conn)
    conn.execute("UPDATE chat_messages SET status = 'working' WHERE id = ? AND status = 'pending'", (assistant_id,))
    conn.commit()
    parent = conn.execute("SELECT p.role FROM chat_messages m JOIN chat_messages p ON p.id = m.parent_message_id"
                          " WHERE m.id = ?", (assistant_id,)).fetchone()
    path = pcq.db_path_of(conn)
    uid = uid_from_db(path) if path else None
    since = recompute_flag.mark(uid)
    job = {"message_id": assistant_id, "sent": qs.job_for_message(conn, assistant_id) is not None,
           "result": {}, "meta": {"recompute": since[0]}}
    try:
        result = _generate(conn, thread_id, user_text, config, chip_id, on_event, cancelled,
                           "regenerate" if parent and parent[0] == "assistant" else None, job)
    except Exception as exc:
        log.warning("coach 답변 생성 실패 thread=%s: %s", thread_id, exc, exc_info=True)
        retry_locked(lambda: _store_crash(conn, assistant_id), limit_sec=STORE_RETRY_SEC)
        return row_view(conn, assistant_id)
    if (cancelled and cancelled()) or result.engine.status == "cancelled":
        status = "cancelled"
        result = ChatResult("", engine_for_stopped(result.engine.attempts), as_of=result.as_of)
    elif result.engine.status == "error":
        status = "error"
    else:
        status = "fallback" if result.engine.status == "fallback" else "done"
    during = bool(job["result"].get("recompute")) or recompute_flag.overlapped(uid, since)
    retry_locked(lambda: _store_reply(conn, thread_id, result, assistant_id, status, during),
                 limit_sec=STORE_RETRY_SEC)
    return row_view(conn, assistant_id)
