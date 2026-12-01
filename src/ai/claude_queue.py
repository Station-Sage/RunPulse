"""claude_queue 앱 측 클라이언트 — 큐에 job 을 넣고 결과를 폴링한다 (flask 의존 없음)."""
from __future__ import annotations

import json
import sqlite3
import time

from src import db_coach
from src.ai import queue_state
from src.ai_worker import queue_store as qs

QUEUE_WAIT_SEC = 10.0
POLL_SEC = 0.25
LOCK_MARGIN_SEC = 120.0     # 상한 뒤에도 DB 잠금으로 마감하지 못하면 이만큼 더 시도하고 포기한다


def enabled_for(config: dict | None, uid: str | None) -> bool:
    cfg = ((config or {}).get("ai") or {}).get("claude_queue") or {}
    return bool(cfg.get("enabled")) and bool(uid) and uid in (cfg.get("uids") or [])


def status(conn, config: dict | None, uid: str | None) -> dict:
    """{enabled, worker_up, available} — worker_up 은 하트비트·일시정지 기준."""
    en = enabled_for(config, uid)
    up = qs.worker_available(db_coach.attach(conn))
    return {"enabled": en, "worker_up": up, "available": en and up}


def run_job(db_path, *, kind: str, model: str, prompt: str, deadline_sec: float, system_ctx: str | None = None,
            tools: str = "none", allowed_tools: list[str] | None = None, queue_wait: float = QUEUE_WAIT_SEC,
            sleep=time.sleep, thread_key: str | None = None, ctx_hash: str | None = None,
            history: list[dict] | None = None, retire: str | None = None, on_progress=None, should_cancel=None,
            message_id: int | None = None, meta: dict | None = None, on_state=None) -> dict:
    """job 을 넣고 끝날 때까지 기다린다. {ok, text, reason, job_id, queue_ms, meta}.

    thread_key/ctx_hash/history/retire 는 상주 세션(코치) 용. on_progress(progress_json, partial_text) 는 진행 변화 시,
    on_state(화면 상태 dict)는 queue_state.describe 가 달라질 때, should_cancel() 이 참이면 취소를 요청한다.

    message_id 가 없으면(배경 작업): queue_wait 안에 아무도 집지 않으면 취소하고 reason=cq_timeout.
    message_id 가 있으면(화면이 기다리는 답, ADR-085): 그 답의 job 이 이미 있으면 다시 넣지 않고 이어서 기다린다.
    대기만으로 포기하지 않고 deadline_sec 가 보낸 때부터의 상한이며, 취소는 엔진이 멈춘 것을 확인한 뒤 돌려준다.
    meta 는 job 에 함께 저장해 이어 기다릴 때 돌려받는다.
    """
    conn = db_coach.connect(db_path)
    try:
        job = qs.job_for_message(conn, message_id) if message_id is not None else None
        if job is None:
            inp = {"prompt": prompt}
            for key, value in (("allowed_tools", allowed_tools), ("history", history), ("retire", retire),
                               ("meta", meta)):
                if value:
                    inp[key] = value
            ttl = deadline_sec if message_id is not None else queue_wait + deadline_sec + 30
            jid = qs.enqueue(conn, kind=kind, model=model, input_json=json.dumps(inp, ensure_ascii=False),
                             system_ctx=system_ctx, tools=tools, thread_key=thread_key, ctx_hash=ctx_hash,
                             ttl_sec=int(ttl), message_id=message_id)
        else:
            jid = job["id"]
        limit = None if message_id is not None else (queue_wait, queue_wait + deadline_sec)
        return _wait(conn, jid, limit=limit, give_up=deadline_sec + queue_state.GRACE_SEC + LOCK_MARGIN_SEC,
                     sleep=sleep, on_progress=on_progress, on_state=on_state, should_cancel=should_cancel)
    finally:
        conn.close()


def _result(job: dict, *, screen: bool) -> dict:
    try:
        meta = json.loads(job["input_json"] or "{}").get("meta") or {}
    except ValueError:
        meta = {}
    ok = job["state"] == "done" and not (screen and job["cancel_requested"])
    reason = None if ok else job["error_reason"] or job["state"]
    if screen and job["cancel_requested"] and job["state"] in ("done", "cancelled"):
        reason = "cancelled"
    return {"ok": ok, "text": (job["result_text"] or "") if ok else "", "reason": reason, "job_id": job["id"],
            "queue_ms": job["queue_ms"], "meta": meta}


def _wait(conn, jid: int, *, limit: tuple[float, float] | None, give_up: float, sleep, on_progress, on_state,
          should_cancel) -> dict:
    """job 이 끝날 때까지. limit=(대기, 전체) 초는 배경 작업의 시한, None 이면 화면 작업(queue_state 가 마감)."""
    start = time.monotonic()
    seen, shown, asked = ("", ""), None, False
    while True:
        waited = time.monotonic() - start
        try:
            job = qs.get_job(conn, jid)
            finished = job["state"] in qs.TERMINAL
            progress = (job["progress_json"], job["partial_text"])
            if on_progress and progress != seen and (not finished or job["state"] == "done"):
                seen = progress
                on_progress(progress[0], progress[1] or "")
            if finished:
                return _result(job, screen=limit is None)
            if should_cancel and not asked and should_cancel():
                qs.request_cancel(conn, jid)
                asked = True
                continue
            if on_state:
                view = queue_state.describe(conn, job)
                key = view and (view["phase"], view["label"], view["news"])
                if view and key != shown:
                    shown = key
                    on_state(view)
            if limit is None:
                queue_state.enforce_limits(conn, jid)
            elif (job["state"] == "queued" and waited > limit[0]) or waited > limit[1]:
                conn.execute("UPDATE ai_jobs SET cancel_requested=1 WHERE id=?", (jid,))
                conn.execute("UPDATE ai_jobs SET state='cancelled', error_reason='cq_timeout', finished_at=?"
                             " WHERE id=? AND state='queued'", (qs.now_iso(), jid))
                return {"ok": False, "text": "", "reason": "cq_timeout", "job_id": jid, "queue_ms": None, "meta": {}}
        except sqlite3.OperationalError as e:   # 엔진이 잠깐 coach.db 를 잠근 것 — 답을 끊지 않고 다시 본다
            if "locked" not in str(e).lower() and "busy" not in str(e).lower():
                raise
            if waited > give_up:
                raise
        sleep(POLL_SEC)
