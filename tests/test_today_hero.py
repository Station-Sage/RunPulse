"""tests/test_today_hero.py — Today 히어로 state 판정·주간 스트립·게이지(10-today design §2.4·§7.3)."""
from __future__ import annotations

import sqlite3

import pytest

from src.db_setup import create_tables, migrate_db
from src.services import today_hero
from src.services.today_readiness import build_readiness
from src.training.goals import add_goal

DAY = "2026-09-29"  # 화요일 — 주 월(09-28)~일(10-04)


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    create_tables(c)
    migrate_db(c)
    yield c
    c.close()


def _goal(conn, race_date="2026-12-06"):
    gid = add_goal(conn, "테스트 대회", 42.195, race_date=race_date)
    conn.execute("UPDATE goals SET created_at = '2026-09-01 00:00:00', plan_weeks = 14 WHERE id = ?", (gid,))


def _plan(conn, d, wtype, km):
    conn.execute("INSERT INTO planned_workouts (date, workout_type, distance_km, source, completed, goal_id)"
                 " VALUES (?, ?, ?, 'planner', 0, 1)", (d, wtype, km))


def _act(conn, d, km):
    conn.execute(
        "INSERT INTO activity_summaries (source, source_id, name, activity_type, start_time,"
        " distance_m, duration_sec, avg_pace_sec_km) VALUES ('garmin', ?, 'Run', 'running', ?, ?, ?, 360)",
        (f"{d}-{km}", f"{d}T07:00:00", km * 1000, km * 360))
    return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def _link(conn, d, act_id):
    conn.execute("UPDATE planned_workouts SET matched_activity_id = ? WHERE date = ?", (act_id, d))


def _state(conn, day=DAY):
    week = today_hero.build_week(conn, day)
    return today_hero.build_briefing_state(conn, day, week)


def test_no_goal_is_no_plan(conn):
    assert _state(conn)["state"] == "no_plan"


def test_planned_session_not_run_is_pre(conn):
    _goal(conn)
    _plan(conn, DAY, "easy", 8.0)
    b = _state(conn)
    assert b["state"] == "pre" and b["session"]["title"] == "이지런"
    assert b["session"]["distance_m"] == 8000 and b["verdict"] in ("as_planned", "up", "down")


def test_run_on_planned_day_is_done_with_ratio(conn):
    _goal(conn)
    _plan(conn, DAY, "easy", 8.0)
    _act(conn, DAY, 8.0)
    b = _state(conn)
    assert b["state"] == "done" and b["today_result"]["plan_ratio_pct"] == 100


def test_run_on_rest_day_is_extra(conn):
    _goal(conn)
    _plan(conn, DAY, "rest", None)
    _plan(conn, "2026-09-30", "easy", 6.0)
    _act(conn, DAY, 5.0)
    b = _state(conn)
    assert b["state"] == "extra" and b["today_result"]["plan_ratio_pct"] is None


def test_rest_day_without_run(conn):
    _goal(conn)
    _plan(conn, DAY, "rest", None)
    assert _state(conn)["state"] == "rest"


def test_race_week_and_race_day_take_precedence(conn):
    _goal(conn, race_date="2026-10-04")
    _plan(conn, DAY, "easy", 5.0)
    assert _state(conn)["state"] == "race_week"
    assert _state(conn, "2026-10-04")["state"] == "race_day"


def test_race_week_carries_todays_session_and_result(conn):
    _goal(conn, race_date="2026-10-04")
    _plan(conn, DAY, "interval", 5.0)
    b = _state(conn)
    assert b["state"] == "race_week" and b["session"]["title"] == "인터벌"
    assert b["session"]["distance_m"] == 5000
    _act(conn, DAY, 5.0)
    b = _state(conn)
    assert b["state"] == "race_week" and b["today_result"]["plan_ratio_pct"] == 100


def test_week_summary_km_and_key_sessions(conn):
    _goal(conn)
    _plan(conn, "2026-09-28", "easy", 8.0)
    _plan(conn, DAY, "interval", 10.0)
    _plan(conn, "2026-10-03", "long", 20.0)
    _act(conn, "2026-09-28", 8.0)
    _link(conn, DAY, _act(conn, DAY, 10.0))
    w = today_hero.build_week(conn, DAY)
    assert len(w["days"]) == 7
    assert w["plan_km"] == 38.0 and w["done_km"] == 18.0
    assert (w["key_done"], w["key_total"]) == (1, 2)
    assert [d["today"] for d in w["days"]].count(True) == 1


def test_readiness_delta_and_missing(conn):
    conn.execute("INSERT INTO metric_store (scope_type, scope_id, metric_name, numeric_value, provider,"
                 " is_primary) VALUES ('daily', ?, 'utrs', 70, 'runpulse', 1)", (DAY,))
    conn.execute("INSERT INTO metric_store (scope_type, scope_id, metric_name, numeric_value, provider,"
                 " is_primary) VALUES ('daily', '2026-09-28', 'utrs', 64, 'runpulse', 1)")
    r = build_readiness(conn, DAY)
    assert r["utrs"]["value"] == 70 and r["utrs"]["delta_1d"] == 6.0
    assert r["utrs"]["status_label"] and r["cirs"] is None and r["tsb"] is None


def test_race_summary_none_without_goal(conn):
    assert today_hero.build_race_summary(conn, DAY) is None


def test_race_summary_without_prediction(conn):
    _goal(conn)
    s = today_hero.build_race_summary(conn, DAY)
    assert s["days_left"] == 68 and s["pred_sec"] is None and s["range_kind"] is None


def test_race_summary_uses_self_row_range():
    hub = {"goal": {"days_left": 56, "name": "M", "distance_km": 42.195, "target_time_sec": 11940},
           "prediction": {"value_sec": 13200, "compare": {"rows": [
               {"key": "garmin", "low_sec": 1, "high_sec": 2},
               {"key": "self", "low_sec": 12360, "high_sec": 14580, "confidence": 0.3}]}}}
    s = today_hero.build_race_summary(None, DAY, hub)
    assert (s["pred_sec"], s["low_sec"], s["high_sec"], s["target_sec"]) == (13200, 12360, 14580, 11940)
    assert s["range_kind"] == "model_envelope" and s["confidence"] == 0.3


def test_extras_include_race_summary(conn):
    assert today_hero.build_today_extras(conn, None, DAY)["race_summary"] is None


def test_rest_by_adjustment_keeps_reason(conn, monkeypatch):
    """코치가 휴식으로 조정한 날 — rest 상태에도 조정 사유가 실린다."""
    _goal(conn)
    _plan(conn, DAY, "interval", 8.0)
    _plan(conn, "2026-09-30", "easy", 6.0)
    adj = {"id": 1, "date": DAY, "workout_type": "interval", "distance_km": 8.0, "adjusted": True,
           "adjusted_type": "rest", "original_type": "interval", "adjustment_reason": "피로도 높음",
           "volume_boost": False, "boost_held": False}
    monkeypatch.setattr(today_hero, "todays_adjustment_with_hold", lambda c, d: adj)
    week = today_hero.build_week(conn, DAY)
    for d in week["days"]:
        if d["date"] == DAY:
            d["state"] = "rest"
    out, _ = today_hero.briefing_core(conn, DAY, week)
    assert out["state"] == "rest" and out["adjustment"]["reason"] == "피로도 높음"
    assert out["adjustment"]["to"] == "휴식" and out["verdict"] == "down"
    assert out["session"]["date"] == "2026-09-30"
