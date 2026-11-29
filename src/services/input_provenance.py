"""계산 지표 입력의 출처(provider) — 게이지 배지와 분해(explain) 시트가 같이 쓴다(AUD-7497cf·10007c).

metric_store 입력은 행의 provider, daily_wellness 코어 값(수면·HRV·Body Battery·스트레스)은
daily_wellness_source 에 기록된 출처를 쓴다. 기록이 없으면 provider=None("출처 미상") — 추정해서 채우지 않는다.
"""
from __future__ import annotations

import sqlite3

from src.utils.db_helpers import get_primary_metric
from src.utils.wellness_source import providers_for

_RUNPULSE = "runpulse:formula_v1"
# 게이지 → (key, 라벨, 원천). 원천 'wellness'=daily_wellness 컬럼, 'metric'=metric_store 지표.
_INPUTS: dict[str, tuple[tuple[str, str, str, str], ...]] = {
    "utrs": (
        ("body_battery", "Body Battery", "wellness", "body_battery_high"),
        ("tsb", "TSB", "metric", "tsb"),
        ("sleep", "수면", "wellness", "sleep_score"),
        ("hrv", "HRV", "wellness", "hrv_weekly_avg"),
        ("stress", "스트레스", "wellness", "avg_stress"),
    ),
    "cirs": (
        ("acwr", "ACWR", "metric", "acwr"),
        ("lsi", "부하 스파이크(LSI)", "metric", "lsi"),
        ("ctl", "CTL", "metric", "ctl"),
        ("tsb", "TSB", "metric", "tsb"),
    ),
    "tsb": (("ctl", "CTL", "metric", "ctl"), ("atl", "ATL", "metric", "atl")),
}


def metric_provider(conn: sqlite3.Connection, day: str, name: str) -> str | None:
    """계산기가 실제로 읽는 행의 provider — RunPulse 공식 행 우선, 없으면 대표(primary) 행."""
    row = conn.execute(
        "SELECT provider FROM metric_store WHERE scope_type='daily' AND scope_id=? AND metric_name=?"
        " AND provider=? AND numeric_value IS NOT NULL", (day, name, _RUNPULSE)).fetchone()
    if row:
        return row[0]
    primary = get_primary_metric(conn, "daily", day, name)
    return primary.get("provider") if primary and primary.get("numeric_value") is not None else None


def input_sources(conn: sqlite3.Connection, day: str, gauge: str) -> list[dict]:
    """[{key, label, provider|None}] — 값이 있는 입력만. 게이지 값 자체가 외부 provider 값이면 [](계산 입력 아님)."""
    row = get_primary_metric(conn, "daily", day, gauge)
    if not row or not str(row.get("provider") or "").startswith("runpulse"):
        return []
    cur = conn.execute("SELECT * FROM daily_wellness WHERE date = ?", (day,))
    found = cur.fetchone()
    wellness = dict(zip([d[0] for d in cur.description], found)) if found else {}
    sources = providers_for(conn, day)
    out = []
    for key, label, origin, name in _INPUTS.get(gauge, ()):
        if origin == "wellness":
            if wellness.get(name) is not None:
                out.append({"key": key, "label": label, "provider": sources.get(name)})
        elif (provider := metric_provider(conn, day, name)) is not None:
            out.append({"key": key, "label": label, "provider": provider})
    return out
