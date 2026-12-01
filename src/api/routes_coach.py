"""/api/v1/coach — threads(+:id, +:id/messages) · messages(:id, /stream, /cancel, /regenerate) · suggestions · activity-context · engine · consent.

전송 계열은 pending 행을 즉시 돌려주고 coach_async 워커가 답변을 만든다(design §6.2).
"""
from __future__ import annotations

import sqlite3

from flask import Response, request, stream_with_context

from src import db_coach
from src.ai.coach_rule_types import CHIP_TEXT
from src.services import input_limits
from src.services import (coach_async, coach_consent, coach_engine_health, coach_resume, coach_service,
                          coach_threads)
from src.utils.config import load_config
from src.utils.user_context import db_path, get_current_user_id

from . import api_bp, api_error, api_ok
from .validation import dict_field, enum_field, int_field, json_object, parse_args, parse_body, str_field


_CLIENT_MSG_ID = str_field(input_limits.CLIENT_MSG_ID_MAX)
_THREADS_ARGS = {"limit": int_field(1, coach_threads.THREADS_PAGE_MAX), "offset": int_field(0, 10**6)}


def _message_schema(text_key: str, *, with_context: bool = False) -> dict:
    schema = {
        text_key: str_field(input_limits.COACH_MESSAGE_MAX),
        "chip_id": enum_field(CHIP_TEXT),
        "client_msg_id": _CLIENT_MSG_ID,
    }
    if with_context:
        schema["context"] = dict_field({
            "kind": str_field(input_limits.CONTEXT_KIND_MAX),
            "ref": str_field(input_limits.CONTEXT_REF_MAX),
        })
    return schema


def _message_input(text_key: str, *, with_context: bool = False):
    """(검증된 본문 dict, error_response) — 본문 또는 알려진 chip_id 중 하나는 있어야 한다.

    `body[text_key]` 는 앞뒤 공백을 뺀 문자열 또는 None, 스키마 위반은 400 INVALID_PARAM(details),
    JSON 이 아니면 415 — `src/api/validation.py` 규약.
    """
    body, err = parse_body(_message_schema(text_key, with_context=with_context))
    if err:
        return None, err
    if not body[text_key] and not body["chip_id"]:
        return None, api_error("INVALID_PARAM", f"{text_key} 또는 chip_id가 필요합니다.", 400,
                               {text_key: "비어 있을 수 없습니다(chip_id 도 없음)"})
    return body, None


@api_bp.get("/coach/suggestions")
def get_coach_suggestions():
    """지금 규칙 핸들러로 답할 수 있는 추천 칩만 — at=home(기본)."""
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    from src.ai.coach_rule_handlers import suggestion_chips
    conn = sqlite3.connect(str(dpath))
    try:
        suggestions = suggestion_chips(conn)
    finally:
        conn.close()
    return api_ok({"suggestions": suggestions})


@api_bp.get("/coach/activity-context")
def get_coach_activity_context():
    """활동 근거 카드 + 추천 질문 3개 — ?activity={id}."""
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)
    activity_id = request.args.get("activity", type=int)
    if not activity_id:
        return api_error("INVALID_PARAM", "activity 쿼리가 필요합니다.", 400)

    from src.services.coach_activity_context import get_activity_context
    conn = sqlite3.connect(str(dpath))
    try:
        ctx = get_activity_context(conn, activity_id)
    finally:
        conn.close()
    if ctx is None:
        return api_error("NOT_FOUND", "활동을 찾을 수 없습니다.", 404)
    return api_ok({"activity": ctx})


@api_bp.get("/coach/threads")
def get_coach_threads():
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    args, err = parse_args(_THREADS_ARGS)
    if err:
        return err
    conn = sqlite3.connect(str(dpath))
    try:   # C-05: 30개씩 + has_more('더 보기')
        page = coach_service.list_threads_page(conn, args["limit"] or coach_threads.THREADS_PAGE, args["offset"] or 0)
    finally:
        conn.close()
    return api_ok(page)


@api_bp.post("/coach/threads")
def post_coach_threads():
    """새 대화 — 스레드·사용자 메시지·pending 답변을 즉시 돌려주고 답변 생성은 백그라운드에서 시작한다."""
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    body, err = _message_input("initial_message", with_context=True)
    if err:
        return err
    initial_message, chip_id = body["initial_message"], body["chip_id"]

    config = load_config(user_id=get_current_user_id())
    conn = sqlite3.connect(str(dpath))
    try:
        sent = coach_service.create_thread(conn, initial_message, config=config, chip_id=chip_id,
                                           client_msg_id=body["client_msg_id"],
                                           context=body["context"])
    finally:
        conn.close()

    created = sent.pop("created")
    if created:
        coach_async.start(dpath, config, sent["assistant_message"]["id"])
    return api_ok(sent, status=201 if created else 200)


@api_bp.get("/coach/threads/<int:thread_id>")
def get_coach_thread_detail(thread_id: int):
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    conn = sqlite3.connect(str(dpath))
    try:
        detail = coach_service.get_thread(conn, thread_id)
    finally:
        conn.close()

    if detail is None:
        return api_error("NOT_FOUND", f"스레드를 찾을 수 없습니다: {thread_id}", 404)

    return api_ok(detail)


@api_bp.post("/coach/threads/<int:thread_id>/messages")
def post_coach_thread_messages(thread_id: int):
    """메시지 전송 — 사용자 메시지·pending 답변을 즉시 돌려주고 답변 생성은 백그라운드에서 시작한다."""
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    body, err = _message_input("content")
    if err:
        return err
    content, chip_id = body["content"], body["chip_id"]

    config = load_config(user_id=get_current_user_id())
    conn = sqlite3.connect(str(dpath))
    try:
        if coach_service.get_thread(conn, thread_id) is None:
            return api_error("NOT_FOUND", f"스레드를 찾을 수 없습니다: {thread_id}", 404)
        sent = coach_service.add_message(conn, thread_id, content, config=config, chip_id=chip_id,
                                         client_msg_id=body["client_msg_id"])
    finally:
        conn.close()

    created = sent.pop("created")
    if created:
        coach_async.start(dpath, config, sent["assistant_message"]["id"])
    return api_ok(sent, status=201 if created else 200)


@api_bp.get("/coach/messages/<int:message_id>")
def get_coach_message(message_id: int):
    """폴링용 — 스트림이 끊긴 클라이언트가 최종 상태를 확인한다."""
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    coach_resume.ensure_running(dpath, load_config(user_id=get_current_user_id()), message_id)
    conn = sqlite3.connect(str(dpath))
    try:
        message = coach_service.get_message(conn, message_id)
    finally:
        conn.close()
    if message is None:
        return api_error("NOT_FOUND", f"메시지를 찾을 수 없습니다: {message_id}", 404)
    return api_ok({"message": message})


@api_bp.get("/coach/messages/<int:message_id>/stream")
def get_coach_message_stream(message_id: int):
    """SSE — stage · delta · evidence · done · error. Last-Event-ID로 이어받는다."""
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    raw = request.headers.get("Last-Event-ID") or request.args.get("last_event_id") or "0"
    last_id = int(raw) if raw.isdigit() else 0
    config = load_config(user_id=get_current_user_id())
    return Response(stream_with_context(coach_async.stream(dpath, message_id, last_id, config=config)),
                    mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@api_bp.post("/coach/messages/<int:message_id>/cancel")
def post_coach_cancel(message_id: int):
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    status = coach_async.cancel(dpath, message_id, load_config(user_id=get_current_user_id()))
    if status is None:
        return api_error("NOT_FOUND", f"메시지를 찾을 수 없습니다: {message_id}", 404)
    return api_ok({"status": status})


@api_bp.post("/coach/messages/<int:message_id>/regenerate")
def post_coach_regenerate(message_id: int):
    """다시 생성 — mode: 'ai'(기본) | 'rule'(기본 답변). 새 pending 메시지를 돌려주고 생성을 시작한다."""
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    body, err = json_object()  # D-21
    if err:
        return err
    mode = body.get("mode") or "ai"
    if mode not in ("ai", "rule"):
        return api_error("INVALID_PARAM", "mode는 ai 또는 rule이어야 합니다.", 400)

    config = load_config(user_id=get_current_user_id())
    conn = sqlite3.connect(str(dpath))
    try:
        db_coach.attach(conn)
        row = conn.execute("SELECT thread_id, status FROM chat_messages WHERE id = ? AND role = 'assistant'",
                           (message_id,)).fetchone()
        message = coach_service.regenerate(conn, row[0], message_id, config=config) if row else None
    finally:
        conn.close()

    if message is None:
        return api_error("NOT_FOUND", "다시 생성할 메시지를 찾을 수 없습니다.", 404)
    coach_resume.start_regenerated(dpath, config, message_id, message, mode,
                                   old_pending=row[1] in coach_service.PENDING_STATUSES)
    return api_ok({"message": message})


@api_bp.get("/coach/engine")
def get_coach_engine():
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    config = load_config(user_id=get_current_user_id())
    conn = sqlite3.connect(str(dpath))
    try:
        payload = coach_engine_health.get_engine(conn, config)
    finally:
        conn.close()
    return api_ok(payload)


@api_bp.put("/coach/consent")
def put_coach_consent():
    dpath = db_path()
    if not dpath.exists():
        return api_error("NOT_FOUND", "running.db 없음", 503)

    body, err = json_object()  # D-21
    if err:
        return err
    provider = body.get("provider")
    if not provider:
        return api_error("INVALID_PARAM", "provider가 필요합니다.", 400)

    conn = sqlite3.connect(str(dpath))
    try:
        consent = coach_consent.save_consent(
            conn, provider,
            exclude_notes=bool(body.get("exclude_notes", coach_consent.DEFAULT_EXCLUDE_NOTES)),
            tools_enabled=bool(body.get("tools_enabled", True)),
            fallback_enabled=bool(body.get("fallback_enabled", coach_consent.DEFAULT_FALLBACK_ENABLED)),
        )
    except ValueError as exc:
        return api_error("INVALID_PARAM", str(exc), 400)
    finally:
        conn.close()
    return api_ok({"consent": consent})
