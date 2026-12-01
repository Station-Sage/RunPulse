"""Coach 엔진 상태 — 메시지별 엔진 라벨, 최근 20개 집계(H0 배너), GET /coach/engine 페이로드.

외부 provider를 따로 probe하지 않는다 — 저장된 chat_messages.engine_json만 집계한다(design §7.3).
"""
from __future__ import annotations

import json
import re
import sqlite3

from src import db_coach
from src.ai.chat_context_scope import scope_catalog
from src.ai.chat_engine_result import build_chain, fallback_providers
from src.ai.provider_common import CLAUDE_QUEUE, LLM_PROVIDERS, REASON_LABELS, api_key_for, model_for
from src.services.coach_consent import get_consent

WINDOW = 20
DEGRADED_AFTER = 3
_PROVIDER_NAMES = {"claude_queue": "Claude(구독)", "gemini": "Gemini", "groq": "Groq", "openai": "OpenAI", "claude": "Claude"}


def model_label(provider: str, model: str | None) -> str:
    name = _PROVIDER_NAMES.get(provider, provider)
    if not model:
        return name
    if model.startswith(provider + "-"):
        return f"{name} {model[len(provider) + 1:].replace('-', ' ').title()}"
    return f"{name} · {model}"


def reason_label(reason: str | None) -> str:
    return REASON_LABELS.get(reason or "", reason or "알 수 없음")


def failure_history(attempts: list | None) -> str:
    """성공 전에 실패한 시도 → "Gemini 실패(사용량 한도) → " 접두(S4-88, TXT-1 확정). 실패가 없거나 옛 메시지면 ''.

    사유는 REASON_LABELS 에서 괄호 코드("(429)")만 떼어 짧게 쓴다 — 전체 사유는 '원인 보기' 시트가 보여 준다.
    """
    parts = []
    for a in attempts or []:
        if not isinstance(a, dict) or a.get("ok") or not a.get("provider"):
            continue
        short = re.sub(r"\([^()]*\)$", "", reason_label(a.get("reason"))).strip()
        parts.append(f"{_PROVIDER_NAMES.get(a['provider'], a['provider'])} 실패({short})")
    return "".join(f"{p} → " for p in parts)


# C-13: 답변 엔진 표기는 "규칙 답변 (사유)" 한 형식으로 통일한다(TXT-1 확정).
def engine_label(status: str, provider: str | None, model: str | None, tool_calls: int, reason: str | None) -> str:
    if status == "ok":
        base = model_label(provider or "", model)
        return f"{base} · 조회 {tool_calls}회" if tool_calls else base
    if status == "fallback":
        return "규칙 답변 (AI 연결 실패)"
    if status == "rule_only":
        return "규칙 답변 (AI 미설정)"
    if status == "rule_by_choice":
        return "규칙 답변 (직접 선택)" if reason == "user_skip" else "규칙 답변 (AI 끔)"
    if status == "error":
        return f"답변을 만들지 못했어요 ({reason_label(reason)})"
    if status == "cancelled":
        return "중단됨"
    if status == "legacy_rule":
        return "규칙 답변 (이전 방식)"
    return "답변 엔진 정보 없음"


def parse_engine(engine_json: str | None) -> dict | None:
    try:
        data = json.loads(engine_json) if engine_json else None
    except (TypeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def attempt_views(data: dict | None) -> list[dict]:
    """저장된 attempts → [{provider, model, ok, reason}] — '원인 보기'가 이 답변에서 실제로 시도한 provider 를 보여 준다(S4-87).
    전에는 화면이 '지금 설정된 provider' 하나만 보여 재시도한 다른 provider·나중에 바뀐 설정과 어긋났다."""
    out = []
    for a in (data or {}).get("attempts") or []:
        if isinstance(a, dict) and a.get("provider"):
            out.append({"provider": a["provider"], "model": a.get("model"), "ok": bool(a.get("ok")),
                        "reason": a.get("reason")})
    return out


def message_engine_view(engine_json: str | None, ai_model: str | None, row_status: str | None = None) -> dict:
    """저장된 메시지 → {status, label, provider, model, reason}. engine_json이 없는 옛 메시지는 ai_model로 추정.

    행 status가 error/cancelled면 engine_json보다 우선한다(오류 행은 engine_json이 NULL이라 재로딩 시 배너가 사라지던 문제).
    """
    data = parse_engine(engine_json)
    if row_status in ("error", "cancelled"):
        reason = (data or {}).get("fallback_reason")
        return {"status": row_status, "provider": (data or {}).get("provider"), "model": (data or {}).get("model"),
                "reason": reason, "label": engine_label(row_status, None, None, 0, reason),
                "resets_at": (data or {}).get("resets_at"), "attempts": attempt_views(data)}
    if data is None:
        if ai_model and ai_model != "rule":
            return {"status": "ok", "label": model_label(ai_model, None), "provider": ai_model,
                    "model": None, "reason": None}
        return {"status": "legacy_rule", "label": engine_label("legacy_rule", "rule", None, 0, None),
                "provider": "rule", "model": None, "reason": None}
    status = data.get("status", "ok")
    reason = data.get("fallback_reason")
    return {
        "status": status, "provider": data.get("provider"), "model": data.get("model"), "reason": reason,
        "label": (failure_history(data.get("attempts")) if status == "ok" else "")
                 + engine_label(status, data.get("provider"), data.get("model"), data.get("tool_calls", 0), reason),
        "resets_at": data.get("resets_at"), "attempts": attempt_views(data),
    }


def health_summary(conn: sqlite3.Connection) -> dict:
    """최근 20개 assistant 메시지 집계 — 연속 AI 실패(error, 옛 fallback) ≥3이면 degraded(H0 배너), 성공 1회로 해제."""
    db_coach.attach(conn)
    rows = conn.execute(
        "SELECT engine_json, created_at FROM chat_messages"
        " WHERE role = 'assistant' AND engine_json IS NOT NULL ORDER BY id DESC LIMIT ?", (WINDOW,),
    ).fetchall()
    consecutive, counting = 0, True
    last_ok_at, last_error = None, None
    for engine_json, created_at in rows:
        eng = parse_engine(engine_json) or {}
        status = eng.get("status")
        if status == "ok" and last_ok_at is None:
            last_ok_at = created_at
        if status == "fallback" or (status == "error" and eng.get("attempts")):
            if last_error is None:
                first = (eng.get("attempts") or [{}])[0]
                last_error = {"provider": first.get("provider"), "model": first.get("model"),
                              "status": first.get("http_status"), "reason": eng.get("fallback_reason"),
                              "at": created_at}
            if counting:
                consecutive += 1
        elif status == "ok" or status is None:
            counting = False
        # rule_only / rule_by_choice / cancelled / 시도 없는 error(내부 오류)는 연속 실패를 끊지도 늘리지도 않는다
    return {"consecutive_failures": consecutive, "last_ok_at": last_ok_at, "last_error": last_error,
            "degraded": consecutive >= DEGRADED_AFTER}


def get_engine(conn: sqlite3.Connection, config: dict | None) -> dict:
    """GET /coach/engine 페이로드(design §7.2)."""
    selected = ((config or {}).get("ai") or {}).get("provider", "rule")
    consent = get_consent(conn)
    cq_ok = False
    order = ((config or {}).get("ai") or {}).get("fallback_order") or []
    if selected == CLAUDE_QUEUE or CLAUDE_QUEUE in order:
        from src.ai import provider_claude_queue as pcq
        cq_ok = pcq.enabled(conn, config)   # 코치 엔진이 꺼져 있어도 답은 Claude 로 보낸다(실패면 이유를 보인다)
    if selected == CLAUDE_QUEUE:
        mode = "llm" if cq_ok or any(api_key_for(p, config) for p in LLM_PROVIDERS) else "rule_only"
    elif selected not in LLM_PROVIDERS:
        mode = "rule_by_choice"
    elif not any(api_key_for(p, config) for p in LLM_PROVIDERS):
        mode = "rule_only"
    else:
        mode = "llm"
    chain, _ = build_chain(selected, config, consent, True, cq_available=cq_ok)
    # C-17: 동의창에 "실패 시 재시도" 대상 제공자를 이름으로 밝힌다(호출 순서는 build_chain 그대로).
    keyed = [p for p in LLM_PROVIDERS if api_key_for(p, config)]
    fallback = fallback_providers(selected, config, keyed, cq_ok) if selected in LLM_PROVIDERS or selected == CLAUDE_QUEUE else []
    return {
        "mode": mode,
        "selected": {"provider": selected, "model": model_for(selected, config) if selected in LLM_PROVIDERS else None},
        "chain": [{"provider": p, "model": None if p == CLAUDE_QUEUE else model_for(p, config)} for p in chain],
        "fallback_providers": [{"provider": p, "label": _PROVIDER_NAMES.get(p, p)} for p in fallback],
        "fallback_order": ((config or {}).get("ai") or {}).get("fallback_order"),
        "health": health_summary(conn),
        "consent": consent,
        "scope": scope_catalog(),
    }
