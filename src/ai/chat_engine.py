"""AI 채팅 엔진 — 교체 가능 구조.

config.json의 ai.provider 설정에 따라 다른 AI API 호출.
지원: 'rule' (규칙 기반 fallback), 'claude', 'openai', 'genspark'.

모듈 분리:
  - chat_engine_providers.py: 외부 API provider 호출 (Claude/OpenAI/Gemini/Groq/Genspark)
  - chat_engine_rules.py:    규칙 기반 fallback 응답 (chip_id 핸들러 디스패치)
  - chat_prompt.py:          시스템 프롬프트와 질문문 조립
  - chat_engine.py (이 파일): 코어 chat 함수 + re-export
"""
from __future__ import annotations

import logging
import re
import sqlite3
from datetime import date

from src import db_coach

from .chat_engine_result import (
    ChatResult, build_chain, engine_for_failure, engine_for_ok, engine_for_rule, engine_for_stopped, run_chain,
)
from . import provider_claude_queue as pcq
from .provider_common import CLAUDE_QUEUE
from .chat_engine_rules import rule_based_response
from .chat_prompt import _SYSTEM_PROMPT, _build_system_prompt

from .chat_engine_providers import (
    RateLimitError,  # noqa: F401 (re-export)
    call_claude,
    call_gemini,
    call_groq,
    call_openai,
)

log = logging.getLogger(__name__)

def get_ai_provider(config: dict | None = None) -> str:
    """설정에서 AI 제공자 이름 반환."""
    if not config:
        return "rule"
    return config.get("ai", {}).get("provider", "rule")


_TRAILING_RECO = re.compile(r"\n*\[추천:[^\]]*\]\s*$")


def _with_activity_context(conn: sqlite3.Connection, thread_id: int | None, ctx_text: str) -> str:
    """활동 스레드(context_kind='activity')면 대상 활동 한 줄 요약을 컨텍스트 앞에 붙인다."""
    if thread_id is None:
        return ctx_text
    db_coach.attach(conn)
    row = conn.execute("SELECT context_kind, context_ref FROM chat_threads WHERE id = ?",
                       (thread_id,)).fetchone()
    if not row or row[0] != "activity" or not str(row[1] or "").isdigit():
        return ctx_text
    from src.services.coach_activity_context import activity_prompt_summary
    summary = activity_prompt_summary(conn, int(row[1]))
    return f"{summary}\n\n{ctx_text}" if summary else ctx_text


def chat_result(
    conn: sqlite3.Connection,
    user_message: str,
    config: dict | None = None,
    chip_id: str | None = None,
    thread_id: int | None = None,
    consent: dict | None = None,
    require_consent: bool = False,
    on_event=None,
    cancelled=None,
    retire: str | None = None,
    rule_on_failure: bool = True,
    job: dict | None = None,
) -> ChatResult:
    """응답 + 엔진 상태(design §4.1). 동의된 provider만 호출한다.

    consent: coach_consent 행 dict(provider/exclude_notes/tools_enabled/fallback_enabled).
    require_consent=True(Coach v2)면 동의가 없을 때 외부 호출을 하지 않는다.
    on_event("stage", payload)·cancelled()는 비동기 답변 상태 기계(design §6.2)용 훅이다(delta·done은 호출자가 결과로 만든다).
    rule_on_failure=False(화면이 기다리는 답, ADR-085)면 시도한 provider 가 모두 실패했을 때 규칙 답변을 붙이지 않고
    engine.status=error(중단이면 cancelled)로 끝낸다. AI 를 부를 수 없는 설정(규칙 선택·미설정·미동의)은 규칙 답변이다.
    job: {message_id, meta, result, sent} — claude_queue job 을 그 답에 잇는다. sent 면 이미 보낸 job 을 이어 기다린다.
    """
    provider = get_ai_provider(config)
    consent_on = require_consent
    exclude_notes = bool(consent and consent.get("exclude_notes")) if consent_on else False
    tools_on = bool(consent.get("tools_enabled")) if consent_on and consent else True
    cq_wanted = provider == CLAUDE_QUEUE or CLAUDE_QUEUE in (((config or {}).get("ai") or {}).get("fallback_order") or [])
    # 화면 답은 큐를 쓰도록 설정돼 있으면 코치 엔진이 꺼져 있어도 체인에 넣는다 — 그 시도가 "확실한 실패"로 남는다.
    cq_ok = cq_wanted and (pcq.available if rule_on_failure else pcq.enabled)(conn, config)
    chain, empty_reason = build_chain(provider, config, consent, consent_on, cq_available=cq_ok)
    if job and job.get("sent"):   # 이미 보낸 질문 — 앞 순서의 provider 를 다시 부르지 않고 그 job 부터
        chain = chain[chain.index(CLAUDE_QUEUE):] if CLAUDE_QUEUE in chain else [CLAUDE_QUEUE]

    chat_history = _load_recent_chat(conn, limit=6, thread_id=thread_id)
    sent_scope: list | None = None
    text: str | None = None
    used: str | None = None
    attempts: list = []
    cq: dict | None = None
    if chain:
        from .suggestions import CHIP_REGISTRY
        prompt_is_free = not (chip_id and chip_id in CHIP_REGISTRY)
        if not prompt_is_free:
            from .briefing import build_chip_prompt
            prompt = build_chip_prompt(conn, chip_id)
        else:
            from .chat_context import build_chat_context_scoped
            ctx_text, sent_scope = build_chat_context_scoped(
                conn, user_message, chat_history, provider=provider, exclude_notes=exclude_notes)
            ctx_text = _with_activity_context(conn, thread_id, ctx_text)
            prompt = _build_system_prompt(ctx_text, user_message, chat_history)
            if CLAUDE_QUEUE in chain:
                from .coach_cq_context import build_cq
                cq, cq_prompt = build_cq(conn, system_prompt=_SYSTEM_PROMPT, thread_id=thread_id, today_ctx=ctx_text,
                                         user_message=user_message, history=chat_history, retire=retire)
                prompt = (cq_prompt, prompt)
        if job and CLAUDE_QUEUE in chain:
            cq = {**(cq or {}), "message_id": job["message_id"], "result": job["result"],
                  "meta": {**job.get("meta", {}), "sent_scope": sent_scope}}
        text, used, attempts = run_chain(conn, prompt, config, chain, tools=tools_on,
                                         on_event=on_event, cancelled=cancelled, cq=cq)

    as_of = date.today().isoformat()
    if not rule_on_failure:
        if (cancelled is not None and cancelled()) or any(a.reason == "cancelled" for a in attempts):
            return ChatResult("", engine_for_stopped(attempts), as_of=as_of)
        if attempts and not (text and used):
            return ChatResult("", engine_for_failure(attempts), as_of=as_of)
    if text and used:
        if used == CLAUDE_QUEUE and job:   # 이어 기다린 job 은 보낼 때의 전송 범위
            sent_scope = job["result"].get("sent_scope", sent_scope)
        text = _TRAILING_RECO.sub("", text).rstrip() or text
        return ChatResult(text, engine_for_ok(used, attempts), as_of=as_of, sent_scope=sent_scope,
                          followups=llm_followups(conn, user_message, chip_id))
    if on_event is not None:
        on_event("stage", {"key": "rule", "label": "기본 답변 준비 중", "tool": None})
    answer = rule_based_response(conn, user_message, chip_id)
    return ChatResult(answer.text, engine_for_rule(provider, config, empty_reason, attempts),
                      evidence=answer.evidence, followups=list(answer.followups), as_of=as_of)


def llm_followups(conn: sqlite3.Connection, user_message: str, chip_id: str | None) -> list[str]:
    """LLM 답변에도 후속 칩을 붙인다 — 답할 수 있는 칩 중 질문과 가까운 순, 방금 누른 칩은 제외."""
    from .coach_rule_handlers import answerable_chips
    from .coach_rule_intent import rank_followups
    try:
        chips, _ = rank_followups(user_message, [c for c in answerable_chips(conn) if c != chip_id])
    except sqlite3.Error:
        return []
    return chips


def chat(
    conn: sqlite3.Connection,
    user_message: str,
    config: dict | None = None,
    chip_id: str | None = None,
    thread_id: int | None = None,
) -> tuple[str, str]:
    """v1 /ai-coach 호환 래퍼 — (응답 텍스트, 응답한 provider 이름 또는 "rule").

    thread_id를 주면 그 스레드의 이력만, None이면 기존처럼 전체 최근 메시지를 컨텍스트로 쓴다.
    """
    result = chat_result(conn, user_message, config, chip_id, thread_id)
    return result.text, result.engine.provider


def _build_chat_provider_chain(selected: str, config: dict | None) -> list[str]:
    """채팅용 provider 시도 순서."""
    ai_cfg = (config or {}).get("ai", {})
    chain = []
    _PROVIDERS = {"gemini", "groq", "claude", "openai"}
    if selected in _PROVIDERS:
        chain.append(selected)
    if "gemini" not in chain and ai_cfg.get("gemini_api_key"):
        chain.append("gemini")
    if "groq" not in chain and ai_cfg.get("groq_api_key"):
        chain.append("groq")
    return chain


def _call_provider(provider: str, prompt: str, config: dict | None) -> str | None:
    """단일 provider 호출. 성공 시 텍스트, 실패/429 시 None."""
    _dispatch = {
        "gemini": call_gemini, "groq": call_groq,
        "claude": call_claude, "openai": call_openai,
    }
    fn = _dispatch.get(provider)
    if not fn:
        return None
    try:
        result = fn(prompt, config)
        if result and "설정되지 않았습니다" not in result and "실패" not in result:
            return result
        return None
    except RateLimitError:
        log.warning("%s 429 rate limit → 다음 provider로 전환", provider)
        return None
    except Exception as exc:
        log.warning("provider '%s' 호출 실패: %s", provider, exc)
        return None


def _load_recent_chat(
    conn: sqlite3.Connection, limit: int = 3, thread_id: int | None = None,
) -> list[dict]:
    """최근 채팅 이력 로드 (프롬프트 컨텍스트용).

    thread_id가 주어지면 그 스레드로만 필터링한다(Phase 7 Coach). None이면 기존
    v1 동작대로 전체 최근 메시지를 사용한다.
    """
    try:
        db_coach.attach(conn)
        if thread_id is not None:
            rows = conn.execute(
                "SELECT role, content FROM chat_messages WHERE thread_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (thread_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT role, content FROM chat_messages ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [{"role": r[0], "content": r[1]} for r in reversed(rows)]
    except Exception:
        return []
