"""AI 설정 페이지 서비스 — provider·키 상태·전송 범위·7일 사용량·연결 테스트 (F-DATA-12, ADR-030).

키 값은 어떤 응답에도 싣지 않는다(상태와 끝 4자리 마스크만). 전송 범위는 chat_context_scope.scope_catalog() 기준이고
사용자가 끌 수 있는 항목은 체크인 메모(exclude_notes)뿐이다.
"""
from __future__ import annotations

import re
import sqlite3

from src import db_coach
from src.ai.chat_engine_result import FALLBACK_ORDER, MAX_FALLBACKS
from src.ai.provider_common import CLAUDE_QUEUE, LLM_PROVIDERS, ProviderError, api_key_for, model_for
from src.services import coach_consent, coach_engine_health
from src.utils.config import save_config

PROVIDER_CHOICES = ("rule", CLAUDE_QUEUE, *LLM_PROVIDERS)
_PING_PROMPT = "ping. 한 단어로 답하세요."


def mask_key(key: str) -> str:
    return "" if not key else "••••" + key[-4:] if len(key) > 8 else "••••"


def key_state(provider: str, config: dict, health: dict) -> str:
    """set | missing | invalid (마지막 오류가 401이고 이후 성공이 없으면 invalid)."""
    if not api_key_for(provider, config):
        return "missing"
    err = health.get("last_error") or {}
    if err.get("provider") == provider and err.get("reason") == "http_401" and not health.get("last_ok_at"):
        return "invalid"
    return "set"


def usage_7d(conn: sqlite3.Connection) -> dict:
    db_coach.attach(conn)
    rows = conn.execute(
        "SELECT engine_json FROM chat_messages WHERE role='assistant' AND engine_json IS NOT NULL"
        " AND created_at >= datetime('now', '-7 days')").fetchall()
    by_provider: dict[str, int] = {}
    total = fallback = rule = tool_calls = 0
    for (raw,) in rows:
        eng = coach_engine_health.parse_engine(raw) or {}
        status = eng.get("status")
        total += 1
        tool_calls += int(eng.get("tool_calls") or 0)
        if status == "ok":
            by_provider[eng.get("provider") or "?"] = by_provider.get(eng.get("provider") or "?", 0) + 1
        elif status == "fallback" or (status == "error" and eng.get("attempts")):
            fallback += 1
        elif status in ("rule_only", "rule_by_choice"):
            rule += 1
    return {"messages": total, "by_provider": by_provider, "fallback": fallback, "rule": rule, "tool_calls": tool_calls}


def _effective_order(config: dict, selected: str) -> list[str]:
    raw = (config.get("ai") or {}).get("fallback_order")
    return [p for p in (FALLBACK_ORDER if raw is None else raw) if p != selected][:MAX_FALLBACKS]


def build_view(conn: sqlite3.Connection, config: dict, user_id: str | None = None) -> dict:
    from src.ai.llm_budget import usage_today
    from src.utils.user_context import resolve_user_id
    engine = coach_engine_health.get_engine(conn, config)
    health = engine["health"]
    consent = engine["consent"] or {}
    providers = [{"provider": p, "model": model_for(p, config), "key_state": key_state(p, config, health),
                  "key_mask": mask_key(api_key_for(p, config))} for p in LLM_PROVIDERS]
    err = health.get("last_error")
    notes_off = bool(consent.get("exclude_notes"))
    scope = [{**s, "enabled": not (s.get("optional") and notes_off)} for s in engine["scope"]]
    return {
        "provider": engine["selected"]["provider"], "providers": providers, "mode": engine["mode"],
        "fallback_enabled": consent.get("fallback_enabled", True),
        "fallback_order": _effective_order(config, engine["selected"]["provider"]), "exclude_notes": notes_off,
        "consented": bool(consent.get("accepted_at")) and consent.get("provider") == engine["selected"]["provider"],
        "scope": scope, "usage_7d": usage_7d(conn), "usage_today": usage_today(resolve_user_id(user_id)),
        "chain": engine["chain"], "health": health,
        "last_error_label": coach_engine_health.reason_label(err.get("reason")) if err else None,
    }


_KEY_MAX = 256
_KEY_RE = re.compile(r"^[\x21-\x7e]+$")


def key_format_error(key: str) -> str | None:
    """D-23: API 키 형식 — 공백·줄바꿈·제어문자·`<>`·따옴표 없이 인쇄 가능한 ASCII, 256자 이하."""
    if len(key) > _KEY_MAX:
        return f"API 키는 {_KEY_MAX}자 이하예요"
    if not _KEY_RE.match(key) or any(c in key for c in "<>\"'`"):
        return "API 키에 공백·줄바꿈이나 쓸 수 없는 문자가 있어요. 복사한 키를 다시 확인해 주세요"
    return None


def validate_patch(body: dict) -> tuple[dict, str | None]:
    out: dict = {}
    if "provider" in body:
        if body["provider"] not in PROVIDER_CHOICES:
            return {}, f"provider는 {', '.join(PROVIDER_CHOICES)} 중 하나예요"
        out["provider"] = body["provider"]
    if "keys" in body:
        keys = body["keys"]
        if not isinstance(keys, dict) or set(keys) - set(LLM_PROVIDERS):
            return {}, "keys는 provider별 문자열이에요"
        clean = {}
        for p, v in keys.items():
            if not isinstance(v, str):
                return {}, "keys는 provider별 문자열이에요"
            if v.strip():
                if (bad := key_format_error(v.strip())):
                    return {}, bad
                clean[p] = v.strip()
        if clean:  # D-23: 빈 키만 보냈으면 '바꿀 항목 없음'으로 알린다
            out["keys"] = clean
        elif not out and not (set(body) & {"exclude_notes", "fallback_enabled", "fallback_order"}):
            return {}, "API 키를 입력해 주세요"
    for k in ("exclude_notes", "fallback_enabled"):
        if k in body:
            if not isinstance(body[k], bool):
                return {}, f"{k}는 true/false예요"
            out[k] = body[k]
    if "fallback_order" in body:
        order = body["fallback_order"]
        if (not isinstance(order, list) or len(order) > MAX_FALLBACKS or len(set(order)) != len(order)
                or any(p not in (*LLM_PROVIDERS, CLAUDE_QUEUE) for p in order)):
            return {}, f"fallback_order는 중복 없는 provider 최대 {MAX_FALLBACKS}개예요"
        if out.get("provider") in order:
            return {}, "선택한 AI를 폴백 순서에 또 넣을 수 없어요"
        out["fallback_order"] = order
        out["fallback_enabled"] = bool(order)
    return (out, None) if out else ({}, "바꿀 항목이 없어요")


def apply_patch(conn: sqlite3.Connection, config: dict, user_id: str, changes: dict) -> None:
    ai = config.setdefault("ai", {})
    if "provider" in changes:
        ai["provider"] = changes["provider"]
    for p, v in changes.get("keys", {}).items():
        ai[f"{p}_api_key"] = v
    if "fallback_order" in changes:
        ai["fallback_order"] = [p for p in changes["fallback_order"] if p != ai.get("provider")]
    save_config(config, user_id=user_id)
    provider = ai.get("provider", "rule")
    current = coach_consent.get_consent(conn) or {}
    if provider in coach_consent.CONSENT_PROVIDERS and ({"provider", "exclude_notes", "fallback_enabled"} & set(changes) or not current):
        coach_consent.save_consent(
            conn, provider,
            exclude_notes=changes.get("exclude_notes", current.get("exclude_notes", coach_consent.DEFAULT_EXCLUDE_NOTES)),
            tools_enabled=current.get("tools_enabled", True),
            fallback_enabled=changes.get("fallback_enabled",
                                         current.get("fallback_enabled", coach_consent.DEFAULT_FALLBACK_ENABLED)))
    elif current and current.get("provider") in coach_consent.CONSENT_PROVIDERS and {"exclude_notes", "fallback_enabled"} & set(changes):
        coach_consent.save_consent(
            conn, current["provider"],
            exclude_notes=changes.get("exclude_notes", current["exclude_notes"]),
            tools_enabled=current["tools_enabled"],
            fallback_enabled=changes.get("fallback_enabled", current["fallback_enabled"]))


def test_connection(provider: str, config: dict, conn: sqlite3.Connection | None = None) -> dict:
    """아주 짧은 프롬프트 1회 호출. {ok, reason, label, http_status}."""
    from src.ai import llm_budget
    from src.ai.chat_engine_providers import complete

    if provider == CLAUDE_QUEUE:
        return _test_queue(conn, config)
    if not api_key_for(provider, config):
        return {"ok": False, "reason": "no_key", "label": coach_engine_health.reason_label("no_key"), "http_status": None}
    try:
        with llm_budget.scope(None, "test"):
            complete(provider, _PING_PROMPT, config)
    except ProviderError as exc:
        return {"ok": False, "reason": exc.reason, "label": coach_engine_health.reason_label(exc.reason),
                "http_status": exc.http_status}
    return {"ok": True, "reason": None, "label": "연결됐어요", "http_status": None}


def _test_queue(conn: sqlite3.Connection | None, config: dict) -> dict:
    """claude_queue 점검 — 워커 가용 여부만 본다(실제 호출은 쿼터를 쓰지 않도록 생략)."""
    from src.ai import provider_claude_queue as pcq
    if conn is not None and pcq.available(conn, config):
        return {"ok": True, "reason": None, "label": "Claude 큐 워커가 연결돼 있어요", "http_status": None}
    return {"ok": False, "reason": "no_key", "label": "Claude 큐 워커가 꺼져 있거나 허용되지 않은 계정이에요", "http_status": None}
