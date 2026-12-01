"""claude_queue provider 어댑터 — 큐 가용 여부 확인과 ProviderError 매핑 (DESIGN-V2-AI-CLAUDE-QUEUE §E2).

전역 LLM_PROVIDERS 에는 넣지 않는다(키 기반 체인과 별개). 코치 체인은 CLAUDE_QUEUE 를 선두 특수 원소로 다루고(`complete_coach`),
실패(ProviderError)면 동의한 다른 provider 로 넘어간다(ADR-085: 확실한 실패만, 대기·느림으로는 넘어가지 않는다).
요청 스레드에서 기다리지 않는다(백그라운드 스레드 전용).
"""
from __future__ import annotations

import json
import sqlite3

from src import db_coach
from src.ai import claude_queue, llm_budget, queue_state
from src.ai.provider_common import ProviderError

MODEL_FOR_KIND = {"coach": "sonnet", "adherence": "sonnet", "insight_polish": "haiku", "narrative": "haiku",
                  "plan_draft": "opus", "deep_analysis": "opus"}
DEADLINE_FOR_KIND = {"coach": 120, "insight_polish": 60, "narrative": 90, "adherence": 90,
                     "plan_draft": 240, "deep_analysis": 240}
_QUOTA_REASONS = {"quota", "quota_sub", "claude_quota"}
_COACH_KEYS = ("thread_key", "ctx_hash", "history", "retire", "should_cancel", "system_ctx", "message_id", "meta",
               "on_state")


def db_path_of(conn: sqlite3.Connection) -> str | None:
    for _seq, name, path in conn.execute("PRAGMA database_list").fetchall():
        if name == "main" and path:
            return path
    return None


def uid_of(conn: sqlite3.Connection) -> str | None:
    p = db_path_of(conn)
    return llm_budget.uid_from_db(p) if p else None


def enabled(conn: sqlite3.Connection, config: dict | None) -> bool:
    """이 사용자에게 Claude 큐를 쓰도록 설정돼 있는가(코치 엔진의 상태와 무관)."""
    try:
        return claude_queue.enabled_for(config, uid_of(conn))
    except Exception:  # noqa: BLE001
        return False


def available(conn: sqlite3.Connection, config: dict | None) -> bool:
    """설정 켜짐 + uid 허용 + 워커 하트비트 정상 + 일시정지 아님."""
    try:
        return claude_queue.status(conn, config, uid_of(conn))["available"]
    except Exception:  # noqa: BLE001 — 큐 테이블 없음 등 → 없는 것으로 취급
        return False


def unavailable_reason(conn: sqlite3.Connection, config: dict | None) -> str:
    """available 이 거짓일 때의 사유 — no_key(설정 안 됨) · engine_off · quota_sub · engine_paused."""
    if not enabled(conn, config):
        return "no_key"
    try:
        return queue_state.engine_trouble(db_coach.attach(conn)) or "engine_off"
    except sqlite3.Error:
        return "engine_off"


def complete(conn: sqlite3.Connection, config: dict | None, *, kind: str, prompt: str,
             model: str | None = None, deadline_sec: float | None = None, **kw) -> str:
    """큐로 한 번 호출해 텍스트를 반환. 사용 불가·실패는 ProviderError(reason).

    message_id(화면이 기다리는 답)를 주면 사유는 화면용 코드이고, 이미 보낸 job 이 있으면 가용 확인 없이 이어서 기다린다.
    result 에 dict 를 주면 job 의 meta 를 채운다.
    """
    screen = kw.get("message_id") is not None
    result = kw.pop("result", None)
    sent = screen and _job_exists(conn, kw["message_id"])
    if not sent and not available(conn, config):
        if screen:
            raise ProviderError(unavailable_reason(conn, config), detail="claude_queue unavailable")
        raise ProviderError("no_key", detail="claude_queue unavailable")
    res = claude_queue.run_job(db_path_of(conn), kind=kind, model=model or MODEL_FOR_KIND.get(kind, "sonnet"),
                               prompt=prompt, deadline_sec=deadline_sec or DEADLINE_FOR_KIND.get(kind, 90), **kw)
    if result is not None:
        result.update(res.get("meta") or {})
    if res["ok"] and res["text"].strip():
        return res["text"]
    reason = res["reason"] or "empty"
    if screen:
        raise ProviderError(queue_state.failure_reason(reason), detail=reason)
    if reason in _QUOTA_REASONS:
        raise ProviderError("quota_sub", detail=reason)
    if reason in ("cq_timeout", "deadline"):
        raise ProviderError("cq_timeout", detail=reason)
    raise ProviderError("unexpected", detail=reason)


def _job_exists(conn: sqlite3.Connection, message_id: int) -> bool:
    return db_coach.attach(conn).execute("SELECT 1 FROM ai_jobs WHERE message_id=? LIMIT 1",
                                         (message_id,)).fetchone() is not None


def try_complete(conn: sqlite3.Connection, config: dict | None, **kw) -> str | None:
    """complete 의 None 반환판 — 체인 폴백용."""
    try:
        return complete(conn, config, **kw)
    except ProviderError:
        return None


def complete_coach(conn, prompt: str, config, stats, on_tool, cq: dict) -> str:
    """코치 한 턴. cq: thread_key/ctx_hash/history/retire/should_cancel/on_progress/deadline_sec/system_ctx 와
    화면 작업이면 message_id/meta/on_state/result."""
    if conn is None:
        raise ProviderError("no_key")
    n_seen = 0
    outer = cq.get("on_progress")

    def progress(pj, partial):
        nonlocal n_seen
        try:
            names = list((json.loads(pj) or {}).get("tools", [])) if pj else []
        except (ValueError, AttributeError):
            names = []
        for n in names[n_seen:]:
            if on_tool is not None:
                on_tool(n)
        n_seen = max(n_seen, len(names))
        if stats is not None:
            stats["tool_calls"] = max(stats.get("tool_calls", 0), n_seen)
            stats["tool_names"] = [str(n) for n in names]
        if outer is not None:
            outer(pj, partial)
    kw = {k: cq[k] for k in _COACH_KEYS if cq.get(k) is not None and cq.get(k) != ""}
    if "result" in cq:
        kw["result"] = cq["result"]
    from src.mcp_remote.policy import LOCAL_ONLY_TOOLS, REMOTE_TOOLS
    return complete(conn, config, kind="coach", prompt=prompt, deadline_sec=cq.get("deadline_sec"),
                    tools="read", allowed_tools=sorted(REMOTE_TOOLS | LOCAL_ONLY_TOOLS), on_progress=progress, **kw)
