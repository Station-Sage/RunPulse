"""심화 분석 → 코치 스레드 — 'AI 분석'을 코치 대화의 첫 답변으로 만든다 (opus 분석 결과 + 후속 칩).

화면 상태·중단·앱 재시작 뒤 잇기는 코치 답과 같다(ADR-085).
"""
from __future__ import annotations

import json
import logging
import sqlite3

from src import db_coach
from src.services import coach_async, coach_service, deep_analysis

log = logging.getLogger(__name__)
FIRST_MESSAGE = "오늘 훈련 상세 분석"
PROVIDER = "claude_queue"
MODEL = "opus"


def _store(conn: sqlite3.Connection, thread_id: int, mid: int, out: dict, tool_calls: int) -> None:
    db_coach.attach(conn)
    state = out.get("state")
    if state == "ready":
        sugg = [s for s in (out.get("suggestions") or []) if isinstance(s, str)][:3]
        engine = {"status": "ok", "provider": PROVIDER, "model": MODEL, "tool_calls": tool_calls}
        conn.execute("UPDATE chat_messages SET content=?, ai_model=?, status='done', engine_json=?, followups_json=?,"
                     " as_of=date('now'), created_at=datetime('now') WHERE id=?",
                     (out["text"], PROVIDER, json.dumps(engine), json.dumps(sugg, ensure_ascii=False), mid))
    elif state == "cancelled":
        conn.execute("UPDATE chat_messages SET status='cancelled', content='' WHERE id=?", (mid,))
    else:
        reason = out.get("reason") or "failed"
        engine = {"status": "error", "provider": PROVIDER, "model": MODEL, "tool_calls": tool_calls,
                  "fallback_reason": reason,
                  "attempts": [{"provider": PROVIDER, "model": MODEL, "ok": False, "reason": reason}]}
        conn.execute("UPDATE chat_messages SET status='error', content='', engine_json=? WHERE id=?",
                     (json.dumps(engine, ensure_ascii=False), mid))
    conn.execute("UPDATE chat_threads SET updated_at=datetime('now') WHERE id=?", (thread_id,))
    conn.commit()


def _execute(run: coach_async._Run, db_file: str, config: dict | None, thread_id: int, mid: int, aid: int,
             replaces: int | None = None) -> None:
    from src.ai import llm_budget
    conn = sqlite3.connect(db_file, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        db_coach.attach(conn)
        conn.execute("UPDATE chat_messages SET status='working' WHERE id=? AND status='pending'", (mid,))
        conn.commit()
        if replaces is not None:
            coach_async.wait_stopped(run, db_file, replaces)
        with llm_budget.scope(llm_budget.uid_from_db(db_file), "deep_analysis"):
            out = deep_analysis.generate(conn, config, aid, message_id=mid, cancelled=run.cancel.is_set,
                                         on_state=lambda view: run.emit("stage", {**view, "provider": PROVIDER}))
        if run.cancel.is_set():
            out = {"state": "cancelled"}
        _store(conn, thread_id, mid, out, 0)
        for name, data in coach_async.replay_events(conn, mid):
            run.emit(name, data)
    except Exception:  # noqa: BLE001
        log.warning("deep thread 실패 message=%s", mid, exc_info=True)
        try:
            conn.execute("UPDATE chat_messages SET status='error', content='' WHERE id=?", (mid,))
            conn.commit()
        except sqlite3.Error:
            pass
        run.emit("error", {"status": "error", "reason": "internal", "attempts": []})
    finally:
        conn.close()
        run.finish()


def run_message(db_file: str, config: dict | None, thread_id: int, mid: int, activity_id: int, *,
                replaces: int | None = None, resumed: bool = False) -> bool:
    """pending 답 하나를 심화 분석으로 채운다. 이미 돌고 있으면 False."""
    run = coach_async.register(mid, resumed=resumed)
    if run is None:
        return False
    coach_async.launch(_execute, (run, db_file, config, thread_id, mid, activity_id, replaces), f"deep-{mid}")
    return True


def activity_of(conn: sqlite3.Connection, message_id: int) -> tuple[int, int] | None:
    """심화 분석 답이면 (thread_id, 활동 id). 첫 질문이 분석 요청이고 스레드가 그 활동을 가리키는 답."""
    src = coach_async.source_text(conn, message_id)
    if src is None or src[1] != FIRST_MESSAGE:
        return None
    row = conn.execute("SELECT context_ref FROM chat_threads WHERE id = ?", (src[0],)).fetchone()
    ref = str(row[0] or "") if row else ""
    if not ref.startswith("act:") or not ref[4:].isdigit():
        return None
    return src[0], int(ref[4:])


def resume(db_file: str, config: dict | None, message_id: int) -> bool:
    """앱이 다시 뜬 뒤 — 보낸 분석 작업에 다시 붙는다. 분석 답이 아니면 False."""
    conn = sqlite3.connect(db_file, timeout=30)
    try:
        found = activity_of(conn, message_id)
    finally:
        conn.close()
    if found is None:
        return False
    run_message(db_file, config, found[0], message_id, found[1], resumed=True)
    return True


def start(db_file: str, config: dict | None, activity_id: int) -> dict:
    """스레드를 만들고 백그라운드에서 분석을 돌린다. 반환 {thread, assistant_message}."""
    conn = sqlite3.connect(db_file, timeout=30)
    try:
        created = coach_service.create_thread(conn, FIRST_MESSAGE, config,
                                              context={"kind": "activity", "ref": deep_analysis.scope_key(activity_id)})
    finally:
        conn.close()
    thread, msg = created["thread"], created["assistant_message"]
    run_message(db_file, config, thread["id"], msg["id"], activity_id)
    return created
