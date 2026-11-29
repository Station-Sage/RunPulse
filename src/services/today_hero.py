"""Today 히어로·주간 스트립 데이터 — briefing.state 판정, 세션·조정·결손 caveat, week_compliance.

design 10-today §2.4(상태 표)·§7.3. 판정(`readiness_decision`)은 fatigue 모듈이, 계획 조정은 adjuster가
하고 여기서는 오늘 상태만 조합한다(새 판정 로직 없음).
"""
from __future__ import annotations

import sqlite3
from datetime import date as _date
from datetime import timedelta

from src.training import week_compliance as wc
from src.services.plan_service import todays_adjustment_with_hold

WORKOUT_LABELS = {
    "easy": "이지런", "tempo": "템포", "interval": "인터벌", "long": "롱런",
    "recovery": "회복런", "race": "레이스", "rest": "휴식", "marathon": "마라톤 페이스", "long_mp": "롱런(MP)", "threshold": "역치",
}
_KEY_TYPES = wc.QUALITY_TYPES | {"long"}


def _label(workout_type: str | None) -> str:
    return WORKOUT_LABELS.get(workout_type or "", workout_type or "")


def race_days_left(conn: sqlite3.Connection, day: str) -> int | None:
    """활성 목표의 대회일까지 남은 일수(목표 없음/지난 대회는 None)."""
    from src.training.goals import get_active_goal
    goal = get_active_goal(conn)
    if not goal or not goal.get("race_date"):
        return None
    left = (_date.fromisoformat(goal["race_date"]) - _date.fromisoformat(day)).days
    return left if left >= 0 else None


def _has_active_goal(conn: sqlite3.Connection) -> bool:
    from src.training.goals import get_active_goal
    return get_active_goal(conn) is not None


def _zone_bpm(conn, zone) -> dict | None:
    if conn is None or zone is None:
        return None
    from src.training.hr_zone_bpm import zone_bpm
    return zone_bpm(conn, zone)


def _session(workout: dict, adjusted_type: str | None = None, conn=None) -> dict:
    wtype = adjusted_type or workout["workout_type"]
    km = workout.get("distance_km")
    return {
        "id": workout.get("id"),
        "date": workout.get("date"),
        "workout_type": wtype,
        "title": _label(wtype),
        "distance_m": round(km * 1000) if km else None,
        "pace_min": workout.get("target_pace_min"),
        "pace_max": workout.get("target_pace_max"),
        "zone": workout.get("target_hr_zone"),
        "zone_bpm": _zone_bpm(conn, workout.get("target_hr_zone")),
    }


def _day_session(d: dict) -> dict:
    """주간 스트립 항목 → 세션 요약(페이스·존 없음)."""
    km = d["planned_km"]
    return {"id": d["session_id"], "date": d["date"], "workout_type": d["workout_type"], "title": d["title"],
            "distance_m": round(km * 1000) if km else None, "pace_min": None, "pace_max": None, "zone": None}


def first_session(conn: sqlite3.Connection, day: str) -> dict | None:
    """플랜 시작 전 안내용 — 활성 플랜의 시작일 이후 첫 훈련 세션(이번 주 밖 포함). 없으면 None."""
    from src.services.plan_service import _effective_start as eff
    from src.training.goals import get_active_goal
    from src.training.planned_query import get_planned_workouts
    goal = get_active_goal(conn)
    start = eff(goal) if goal else None
    if start is None:
        return None
    begin = max(start, _date.fromisoformat(day))
    monday = begin - timedelta(days=begin.weekday())
    for week_start in (monday, monday + timedelta(weeks=1)):
        for w in get_planned_workouts(conn, week_start=week_start, goal_id=goal["id"]):
            if w["date"] >= begin.isoformat() and w["workout_type"] != "rest":
                return _session(w, conn=conn)
    return None


def _week_bounds(day: str) -> tuple[_date, _date]:
    d = _date.fromisoformat(day)
    start = d - timedelta(days=d.weekday())
    return start, start + timedelta(days=6)


def _effective_start(conn: sqlite3.Connection, week_start: _date) -> _date | None:
    """이행 집계 시작일 — plan_service와 같은 규칙(계획 생기기 전 날짜는 집계 제외)."""
    from src.services.plan_service import _effective_start as eff
    from src.training.goals import get_active_goal
    goal = get_active_goal(conn)
    return eff(goal) if goal else week_start


def build_week(conn: sqlite3.Connection, day: str) -> dict:
    """이번 주(월~일) 계획 대비 진행: {done_km, plan_km, key_done, key_total, days[]}."""
    start, end = _week_bounds(day)
    today = _date.fromisoformat(day)
    res = wc.compute(conn, start, end, _effective_start(conn, start), today)
    runs = wc._run_activities(conn, start.isoformat(), end.isoformat())
    days, plan_km, key_done, key_total = [], 0.0, 0, 0
    for e in res["days"]:
        eff = e.get("effective") or {}
        wtype = eff.get("workout_type")
        planned_km = e.get("planned_km")
        if e["state"] == "skipped":  # 직접 건너뛴 날은 원래 계획 기준으로 계속 센다
            orig = wc.original_of(e)
            wtype, planned_km = orig["workout_type"], orig.get("distance_km")
        if e["state"] not in ("rest", "pre_plan", "cross") and planned_km:
            plan_km += planned_km
        if wtype in _KEY_TYPES and e["state"] != "pre_plan":
            key_total += 1
            key_done += e["state"] == "done"
        days.append({
            "date": e["date"], "state": e["state"], "workout_type": wtype,
            "title": _label(wtype) if wtype else None, "planned_km": planned_km,
            "session_id": eff.get("id"), "activity_id": eff.get("matched_activity_id"),
            "substituted": bool(e.get("substituted")), "today": bool(e.get("today")),
        })
    done_km = sum(a["distance_km"] for acts in runs.values() for a in acts)
    return {"done_km": round(done_km, 1), "plan_km": round(plan_km, 1),
            "key_done": key_done, "key_total": key_total, "days": days}


def _today_run(conn: sqlite3.Connection, day: str) -> dict | None:
    acts = wc._run_activities(conn, day, day).get(day) or []
    if not acts:
        return None
    return {"activity_id": acts[0]["id"], "distance_m": round(sum(a["distance_km"] for a in acts) * 1000)}


def _caveats(conn: sqlite3.Connection, config: dict | None) -> list[dict]:
    if config is None:
        return []
    from src.services.sync_state_service import get_sync_state
    return get_sync_state(conn, config)["caveats"]


def build_briefing_state(conn: sqlite3.Connection, day: str, week: dict,
                         config: dict | None = None) -> dict:
    """{state, target_date, verdict, today_result, session, adjustment, hold_reason, reason_wording, caveats}.

    reason_wording: 조정·보류 사유가 있으면 {text, source:'ai'|'rule'} (ADR-059) — 캐시만 읽고, 낡았으면
    백그라운드 생성을 예약한다. 조정 판정 자체는 briefing_core(규칙)가 정한다.
    """
    from src.services import ai_wording_live, today_reason_wording as trw
    out, adj = briefing_core(conn, day, week, config)
    it = trw.item(conn, day, out, adj, week, race_days_left(conn, day))
    out["reason_wording"] = ai_wording_live.present_or_warm(conn, config, trw.SURFACE, it)
    return out


def briefing_core(conn: sqlite3.Connection, day: str, week: dict,
                  config: dict | None = None) -> tuple[dict, dict | None]:
    """규칙 판정만 — (briefing_state, 오늘 조정 결과 dict 또는 None). AI 문구 없음."""
    out: dict = {"state": "no_plan", "target_date": day, "verdict": "as_planned",
                 "today_result": None, "session": None, "adjustment": None, "hold_reason": None,
                 "caveats": _caveats(conn, config)}
    left = race_days_left(conn, day)
    today_day = next((d for d in week["days"] if d["date"] == day), None)
    run = _today_run(conn, day)
    day_state = today_day["state"] if today_day else None
    planned = today_day if day_state not in (None, "rest", "pre_plan", "skipped") else None

    has_goal = _has_active_goal(conn)
    has_plan = has_goal and any(d["workout_type"] for d in week["days"])

    if left == 0:
        out["state"] = "race_day"
    elif left is not None and left <= 7:
        out["state"] = "race_week"
    elif run:
        out["state"] = "done" if planned else "extra"
    elif day_state == "pre_plan" and has_goal and (first := first_session(conn, day)):
        out["state"], out["session"] = "pre_plan", first
    elif day_state == "skipped":
        out["state"], out["session"] = "skipped", _day_session(today_day)
    elif day_state == "done" and not today_day.get("activity_id"):
        out["state"], out["session"] = "completed", _day_session(today_day)  # 활동 연결 없는 수동 완료
    elif planned:
        out["state"] = "pre"
    elif has_plan:
        out["state"] = "rest"
    if run:
        ratio = None
        if planned and planned.get("planned_km"):
            ratio = round(run["distance_m"] / 1000 / planned["planned_km"] * 100)
        out["today_result"] = {**run, "outcome_label": None, "plan_ratio_pct": ratio}

    adj = todays_adjustment_with_hold(conn, day)
    if adj and out["state"] in ("pre", "race_week", "race_day", "rest"):
        if out["state"] != "rest":  # 휴식 날은 아래 '다음 세션' 폴백이 session 을 채운다
            out["session"] = _session(adj, adj["adjusted_type"], conn)
        if adj["adjusted"]:
            out["verdict"] = "down"
            out["adjustment"] = {"reason": adj["adjustment_reason"],
                                 "from": _label(adj["original_type"]),
                                 "to": _label(adj["adjusted_type"])}
        elif adj["volume_boost"]:
            out["verdict"] = "up"
        elif adj.get("boost_held"):
            out["hold_reason"] = adj["hold_reason"]
    if out["session"] is None:
        nxt = next((d for d in week["days"] if d["date"] > day and d["state"] == "upcoming"), None)
        if nxt and out["state"] in ("done", "extra", "rest"):
            out["session"] = _day_session(nxt)
    if out["session"] is None and out["state"] == "race_week" and planned and planned["workout_type"]:
        # 레이스 주간 헤드라인에 오늘 세션 종류를 싣기 위해 조정이 없어도 오늘 계획을 채운다.
        out["session"] = _day_session(planned)
    return out, adj


def build_race_summary(conn: sqlite3.Connection, day: str, hub: dict | None = None) -> dict | None:
    """B4 한 줄용 레이스 요약 — 목표 없으면 None.

    {days_left, name, pred_sec, low_sec, high_sec, range_kind, confidence, target_sec}.
    예측이 없으면 pred_sec 이하는 None(화면은 "예측 수집 중"). 범위는 자체 추정 행의 모델 범위(검증 전이라
    range_kind='model_envelope' — 보정된 80% 구간이 되면 'calibrated80', design 10-today §2.6).
    """
    from src.services.race_hub_service import get_race_hub
    hub = hub if hub is not None else get_race_hub(conn, day)
    goal = hub.get("goal")
    if not goal:
        return None
    pred = hub.get("prediction") or {}
    rows = (pred.get("compare") or {}).get("rows") or []
    own = next((r for r in rows if r.get("key") == "self"), {})
    has_range = own.get("low_sec") is not None and own.get("high_sec") is not None
    return {
        "days_left": goal["days_left"], "name": goal.get("name"), "distance_km": goal.get("distance_km"),
        "pred_sec": pred.get("value_sec"),
        "low_sec": own.get("low_sec") if has_range else None,
        "high_sec": own.get("high_sec") if has_range else None,
        "range_kind": "model_envelope" if has_range else None,
        "confidence": own.get("confidence"),
        "target_sec": goal.get("target_time_sec"),
    }


def build_today_extras(conn: sqlite3.Connection, config: dict | None = None,
                       day: str | None = None) -> dict:
    """`/today` 응답의 v2 확장 필드: as_of / briefing_state / readiness / week_compliance / race_summary."""
    from datetime import datetime

    from src.services.today_readiness import build_readiness, build_readiness_gaps
    day = day or _date.today().isoformat()
    week = build_week(conn, day)
    return {
        "as_of": {"basis": "morning", "date": day, "computed_at": datetime.now().isoformat(timespec="seconds")},
        "briefing_state": build_briefing_state(conn, day, week, config),
        "readiness": build_readiness(conn, day),
        "readiness_gaps": build_readiness_gaps(conn, day),
        "week_compliance": week,
        "race_summary": build_race_summary(conn, day),
    }
