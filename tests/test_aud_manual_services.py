"""AUD 수동 개발분 — 히어로 상태(2fc0cf·3c3a14), CTL 기준일(98113e), 플랜 기준값(dd4c72), 입력 출처(7497cf),
훈련 이야기 근거(4bf512), 훈련 균형 Tanda 근거(0efaf9)."""
from __future__ import annotations

import json
import sqlite3
from datetime import date

import pytest

from src.db_setup import create_tables, migrate_db
from src.services import today_hero
from src.services.input_provenance import input_sources
from src.services.plan_baseline import plan_baseline
from src.services.training_balance_service import _aux
from src.training.goals import add_goal, get_goal
from src.training.planner_config import get_latest_fitness

DAY = "2026-09-29"  # 화요일


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    create_tables(c)
    migrate_db(c)
    yield c
    c.close()


def _goal(conn, created="2026-09-01", race="2026-12-06", weeks=14):
    gid = add_goal(conn, "테스트 대회", 42.195, race_date=race)
    conn.execute("UPDATE goals SET created_at=?, plan_weeks=? WHERE id=?", (f"{created} 00:00:00", weeks, gid))
    return gid


def _plan(conn, d, wtype, km, completed=0):
    return conn.execute(
        "INSERT INTO planned_workouts (date, workout_type, distance_km, source, completed, goal_id)"
        " VALUES (?, ?, ?, 'planner', ?, 1)", (d, wtype, km, completed)).lastrowid


def _metric(conn, day, name, value, provider="runpulse:formula_v1", primary=1):
    conn.execute("INSERT INTO metric_store (scope_type, scope_id, metric_name, numeric_value, provider, is_primary)"
                 " VALUES ('daily', ?, ?, ?, ?, ?)", (day, name, value, provider, primary))


def _state(conn, day=DAY):
    return today_hero.build_briefing_state(conn, day, today_hero.build_week(conn, day))


def test_before_plan_start_is_pre_plan_with_first_session(conn):
    _goal(conn, created="2026-10-01", race="2026-12-06", weeks=8)  # 계획 시작 10-12
    _plan(conn, "2026-10-13", "easy", 6.0)
    b = _state(conn, "2026-10-06")
    assert b["state"] == "pre_plan"
    assert b["session"]["date"] == "2026-10-13" and b["session"]["title"] == "이지런"


def test_user_skip_is_skipped_with_original_session(conn):
    _goal(conn)
    wid = _plan(conn, DAY, "tempo", 8.0)
    conn.execute(
        "INSERT INTO plan_adjustments(workout_id,date,source,op,before_json,after_json,rule_version,decision)"
        " VALUES (?,?,'user','rest',?,?,'user_v1','accepted')",
        (wid, DAY, json.dumps({"workout_type": "tempo", "distance_km": 8.0}),
         json.dumps({"workout_type": "rest", "distance_km": None})))
    b = _state(conn)
    assert b["state"] == "skipped" and b["session"]["workout_type"] == "tempo"


def test_manual_completion_without_activity_is_completed(conn):
    _goal(conn)
    _plan(conn, DAY, "easy", 8.0, completed=1)
    b = _state(conn)
    assert b["state"] == "completed" and b["session"]["title"] == "이지런"


def test_latest_fitness_picks_newest_per_metric(conn):
    _metric(conn, "2026-09-20", "ctl", 30)
    _metric(conn, "2026-09-28", "ctl", 41)
    _metric(conn, "2026-09-29", "atl", 50)
    f = get_latest_fitness(conn)
    assert (f["ctl"], f["atl"], f["tsb"], f["ctl_as_of"]) == (41, 50, 0.0, "2026-09-28")


def test_plan_baseline_delta_and_missing(conn):
    gid = _goal(conn, created="2026-09-01")
    _metric(conn, "2026-08-31", "ctl", 40)
    _metric(conn, "2026-09-28", "ctl", 46)
    _metric(conn, "2026-09-28", "race_pred_vdot", 45)
    b = plan_baseline(conn, get_goal(conn, gid), date(2026, 9, 29))
    items = {i["key"]: i for i in b["items"]}
    assert b["source"] == "goal_created" and b["as_of"] == "2026-09-01" and b["drifted"] is True
    assert (items["ctl"]["base"], items["ctl"]["delta"], items["ctl"]["drifted"]) == (40, 6, True)
    assert items["vdot"]["base"] is None and items["vdot"]["delta"] is None


def test_plan_baseline_uses_started_replan_anchor(conn):
    gid = _goal(conn)
    for anchor in ("2026-09-21", "2026-10-05"):  # 아직 시작 안 한 앵커는 쓰지 않는다
        conn.execute("INSERT INTO plan_replans(goal_id, anchor_monday, start_km, start_long_km, start_source, status,"
                     " replaced_json) VALUES (?,?,30,12,'default','applied','[]')", (gid, anchor))
    b = plan_baseline(conn, get_goal(conn, gid), date(2026, 9, 29))
    assert (b["as_of"], b["source"], b["drifted"]) == ("2026-09-21", "replan", False)


def test_input_sources_unknown_for_wellness_core_without_record(conn):
    conn.execute("INSERT INTO daily_wellness (date, sleep_score) VALUES (?, 80)", (DAY,))
    _metric(conn, DAY, "utrs", 70)
    _metric(conn, DAY, "tsb", -3, provider="intervals", primary=1)
    got = {s["key"]: s["provider"] for s in input_sources(conn, DAY, "utrs")}
    assert got == {"sleep": None, "tsb": "intervals"}


def test_input_sources_empty_for_external_gauge_value(conn):
    _metric(conn, DAY, "tsb", -3, provider="intervals")
    assert input_sources(conn, DAY, "tsb") == []


def test_balance_aux_carries_tanda_basis(conn):
    aux = _aux(conn, DAY, {"tanda_required_km": 70.0, "basis": "goal", "target_pace_s_km": 298}, {})
    assert (aux["tanda_basis"], aux["tanda_target_pace_s_km"]) == ("goal", 298)
