"""앱(웹)이 다시 뜬 뒤 진행 중이던 답 잇기 — 저장된 AI 작업에 다시 붙는다(질문을 다시 보내지 않는다, ADR-085).

AI 작업이 없던 답(다른 AI 호출 중이었거나 보내기 전)은 "실패(중간에 끊김)"로 마감한다.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src import db_coach
from src.ai_worker import queue_store as qs
from src.services import coach_async
from src.services.coach_view import PENDING_STATUSES

log = logging.getLogger(__name__)

GRACE_SEC = 10   # 방금 만든 행은 실행이 붙는 중일 수 있다
_FORMAT = "%Y-%m-%d %H:%M:%S"
_STARTED = datetime.now(timezone.utc).strftime(_FORMAT)


def _just_created(created_at: str | None) -> bool:
    """이 프로세스가 뜬 뒤, GRACE_SEC 안에 만든 행인가."""
    floor = (datetime.now(timezone.utc) - timedelta(seconds=GRACE_SEC)).strftime(_FORMAT)
    return bool(created_at) and created_at >= max(_STARTED, floor)


def ensure_running(db_file: str | Path, config: dict | None, message_id: int) -> str:
    """진행 중인 답에 실행이 없으면 잇는다. "running" · "settled"(진행 중이 아님) · "wait"(막 만든 행) · "interrupted"."""
    run = coach_async._RUNS.get(message_id)
    if run is not None and not run.done:
        return "running"
    conn = db_coach.connect(db_file)
    try:
        row = conn.execute("SELECT status, created_at FROM chat_messages WHERE id = ? AND role = 'assistant'",
                           (message_id,)).fetchone()
        if row is None or row["status"] not in PENDING_STATUSES:
            return "settled"
        job = qs.job_for_message(conn, message_id)
        if job is None:
            if _just_created(row["created_at"]):
                return "wait"
            _mark_interrupted(conn, message_id)
            return "interrupted"
    finally:
        conn.close()
    if job["kind"] == "deep_analysis":
        from src.services import deep_thread
        if not deep_thread.resume(str(db_file), config, message_id):
            return "interrupted"
    else:
        coach_async.start(db_file, config, message_id, resumed=True)
    return "running"


def _mark_interrupted(conn, message_id: int) -> None:
    conn.execute("UPDATE chat_messages SET status = 'error', content = '', engine_json = ? WHERE id = ?"
                 " AND status IN ('pending', 'working')",
                 (json.dumps({"status": "error", "fallback_reason": "interrupted"}), message_id))


def start_regenerated(db_file: str | Path, config: dict | None, old_id: int, new_message: dict, mode: str,
                      old_pending: bool) -> None:
    """다시 생성·규칙 답변으로 만든 새 pending 답을 시작한다. 앞 답이 진행 중이면 그 AI 작업을 멈춘 뒤에.

    심화 분석 답의 '다시 생성'(ai)은 다시 분석한다.
    """
    replaces = old_id if old_pending else None
    if mode == "ai":
        from src.services import deep_thread
        conn = sqlite3.connect(str(db_file))
        try:
            deep = deep_thread.activity_of(conn, old_id)
        finally:
            conn.close()
        if deep:
            deep_thread.run_message(str(db_file), config, deep[0], new_message["id"], deep[1], replaces=replaces)
            return
    coach_async.start(db_file, config, new_message["id"], mode=mode, replaces=replaces)


def resume_pending(db_file: str | Path, config: dict | None) -> int:
    """한 사용자의 진행 중인 답을 모두 잇는다. 이어 실행한 수."""
    conn = db_coach.connect(db_file)
    try:
        ids = [r[0] for r in conn.execute("SELECT id FROM chat_messages WHERE role = 'assistant'"
                                          " AND status IN ('pending', 'working') ORDER BY id").fetchall()]
    finally:
        conn.close()
    return sum(1 for i in ids if ensure_running(db_file, config, i) == "running")


def resume_all() -> None:
    """앱 시작 때 — 모든 사용자의 진행 중인 답. 실패는 로그만(화면을 열면 다시 시도한다)."""
    from src.db_setup import get_db_path
    from src.utils.config import load_config
    from src.utils.user_context import list_user_ids, users_root
    if not users_root().exists():
        return
    for uid in list_user_ids():
        try:
            path = get_db_path(uid, create=False)
            if path.exists():
                resume_pending(path, load_config(user_id=uid))
        except Exception:  # noqa: BLE001
            log.warning("진행 중이던 코치 답을 잇지 못했어요", exc_info=True)
