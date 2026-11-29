"""플랜 기준 상태(CTL·VDOT)와 현재값 차이 — 플랜 헤더의 근거 수치(AUD-dd4c72).

기준 시점 = 시작된 가장 최근 재계획의 앵커 월요일, 없으면 목표 생성일. 저장된 스냅샷이 아니라 그 날짜의
metric_store 값을 읽으므로 과거 재계산으로 값이 달라질 수 있다. 기준일 앞 BASELINE_LOOKBACK_DAYS 안에
값이 없으면 해당 지표는 None("기준값 없음").
"""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta

BASELINE_LOOKBACK_DAYS = 7
CTL_DRIFT_RATIO = 0.10   # |현재−기준| / 기준 이 값 이상이면 재계획 안내
VDOT_DRIFT = 1.0
_METRICS = {"ctl": "ctl", "vdot": "race_pred_vdot"}


def _anchor(conn: sqlite3.Connection, goal: dict, today: date) -> tuple[str, str] | None:
    row = conn.execute(
        "SELECT MAX(anchor_monday) FROM plan_replans WHERE goal_id=? AND status='applied' AND anchor_monday<=?",
        (goal["id"], today.isoformat())).fetchone()
    if row and row[0]:
        return row[0], "replan"
    created = (goal.get("created_at") or "")[:10]
    return (created, "goal_created") if created else None


def _value(conn: sqlite3.Connection, name: str, since: str, until: str) -> float | None:
    row = conn.execute(
        "SELECT numeric_value FROM metric_store WHERE scope_type='daily' AND metric_name=? AND is_primary=1"
        " AND numeric_value IS NOT NULL AND scope_id>=? AND scope_id<=? ORDER BY scope_id DESC LIMIT 1",
        (name, since, until)).fetchone()
    return float(row[0]) if row else None


def plan_baseline(conn: sqlite3.Connection, goal: dict, today: date | None = None) -> dict | None:
    """{as_of, source, items: [{key, base, current, delta, drifted}], drifted} — 기준 시점을 모르면 None."""
    today = today or date.today()
    anchor = _anchor(conn, goal, today)
    if anchor is None:
        return None
    as_of, source = anchor
    since = (date.fromisoformat(as_of) - timedelta(days=BASELINE_LOOKBACK_DAYS)).isoformat()
    items = []
    for key, name in _METRICS.items():
        base = _value(conn, name, since, as_of)
        current = _value(conn, name, "0000-00-00", today.isoformat())
        delta = current - base if base is not None and current is not None else None
        drifted = False
        if delta is not None:
            drifted = abs(delta) >= VDOT_DRIFT if key == "vdot" else (base > 0 and abs(delta) / base >= CTL_DRIFT_RATIO)
        items.append({"key": key,
                      "base": round(base, 1) if base is not None else None,
                      "current": round(current, 1) if current is not None else None,
                      "delta": round(delta, 1) if delta is not None else None,
                      "drifted": drifted})
    return {"as_of": as_of, "source": source, "items": items, "drifted": any(i["drifted"] for i in items)}
