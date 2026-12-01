"""화면이 기다리는 AI 작업의 상태 — 저장된 job·엔진 하트비트에서 화면 문구를 만들고, 상한·엔진 무응답을 마감한다 (ADR-085).

`conn` 은 coach.db 를 직접 연 연결이거나 coach.db 를 붙인 연결. 대기·느림만으로는 아무것도 끝내지 않는다.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from src.ai_worker import queue_store as qs

GRACE_SEC = 30      # 상한이 지난 뒤 엔진이 스스로 끝낼 시간(중단 확인 10초 포함)
_ISO = "%Y-%m-%dT%H:%M:%S.%fZ"
_WAIT_TEXT = {"ahead": "앞 질문을 처리하는 중", "background": "배경 작업을 처리하는 중",
              "engine_silent": "코치 엔진 응답 없음"}
# job 의 실패 사유 → 화면 사유 코드(provider_common.REASON_LABELS). 여기에 없으면 engine_error
_FAILURES = {"quota_sub": "quota_sub", "deadline": "deadline", "expired": "deadline", "stale": "engine_stopped",
             "cancelled": "cancelled", "engine_off": "engine_off", "engine_paused": "engine_paused"}


def failure_reason(job_reason: str | None) -> str:
    return _FAILURES.get(job_reason or "", "engine_error")


def engine_trouble(conn: sqlite3.Connection, now: str | None = None) -> str | None:
    """새 질문을 처리할 수 있으면 None. 아니면 engine_off(하트비트 없음) · quota_sub · engine_paused."""
    ts = now or qs.now_iso()
    rows = conn.execute("SELECT paused_until, last_error FROM ai_worker_state WHERE heartbeat_at >= ?",
                        (qs.shift(ts, -qs.HEARTBEAT_FRESH_SEC),)).fetchall()
    if not rows:
        return "engine_off"
    if any(not r[0] or r[0] <= ts for r in rows):
        return None
    return "quota_sub" if any(r[1] == "quota" for r in rows) else "engine_paused"


def _seconds(start: str, end: str) -> int:
    a, b = (datetime.strptime(t, _ISO).replace(tzinfo=timezone.utc) for t in (start, end))
    return max(0, int((b - a).total_seconds()))


def _wait_reason(conn: sqlite3.Connection, job: dict, now: str) -> str | None:
    if engine_trouble(conn, now) == "engine_off":
        return "engine_silent"
    kinds = {r[0] for r in conn.execute("SELECT kind FROM ai_jobs WHERE state='running' AND id != ?",
                                        (job["id"],)).fetchall()}
    if "coach" in kinds:
        return "ahead"
    return "background" if kinds else None


def describe(conn: sqlite3.Connection, job: dict | None, now: str | None = None) -> dict | None:
    """화면 상태 {key, phase: queued|working|stopping, label, reason, tool, elapsed_s, limit_s, news}. 끝난 job 은 None.

    news 는 엔진이 마지막으로 소식을 남긴 시각 — 값이 그대로면 화면이 "오래 걸려요" 를 띄운다.
    """
    if job is None or job["state"] in qs.TERMINAL:
        return None
    ts = now or qs.now_iso()
    out = {"reason": None, "tool": None, "news": job.get("progress_at"),
           "elapsed_s": _seconds(job["created_at"], ts), "limit_s": _seconds(job["created_at"], job["expires_at"])}
    if job["cancel_requested"]:
        phase, label = "stopping", "중단하는 중"
    elif job["state"] == "queued":
        phase = "queued"
        out["reason"] = _wait_reason(conn, job, ts)
        label = " · ".join(x for x in ("대기 중", _WAIT_TEXT.get(out["reason"] or "")) if x)
    else:
        phase, label = "working", "답 작성 중"
        try:
            progress = json.loads(job.get("progress_json") or "{}")
            tools = progress.get("tools") or []
            if progress.get("phase") == "tool" and tools:
                out["tool"], label = str(tools[-1]), f"데이터 확인 중: {tools[-1]}"
        except (ValueError, AttributeError):
            pass
    return {"key": phase, "phase": phase, "label": label, **out}


def enforce_limits(conn: sqlite3.Connection, job_id: int, now: str | None = None) -> None:
    """엔진이 끝낼 수 없는 경우를 앱이 마감한다: 사용 한도·일시 정지, 처리 중 60초 무응답, 상한(보낸 때부터) 초과.

    대기 중에 엔진이 응답하지 않는 것은 상한까지 기다린다.
    """
    job = qs.get_job(conn, job_id)
    if job is None or job["state"] in qs.TERMINAL:
        return
    ts = now or qs.now_iso()
    if job["state"] == "queued":
        if job["expires_at"] <= ts:
            qs.close_job(conn, job_id, "queued", "expired", "deadline", ts)
            return
        trouble = engine_trouble(conn, ts)
        if trouble in ("quota_sub", "engine_paused"):
            qs.close_job(conn, job_id, "queued", "failed", trouble, ts)
        return
    beat = job["heartbeat_at"] or job["claimed_at"] or job["created_at"]
    if beat < qs.shift(ts, -qs.STALE_SEC):
        stopped = bool(job["cancel_requested"])
        qs.close_job(conn, job_id, "running", "cancelled" if stopped else "failed",
                     "cancelled" if stopped else "stale", ts)
    elif qs.shift(job["expires_at"], GRACE_SEC) <= ts:
        qs.close_job(conn, job_id, "running", "failed", "deadline", ts)
