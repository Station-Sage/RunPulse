"""story_service — 기간 파싱, 월/주 Story 조회, 강도 분포 부족 처리, API 라우트."""
from __future__ import annotations

import sqlite3

import pytest

from src.services import story_period as sp
from src.services import story_service as ss


@pytest.fixture
def conn(tmp_path, monkeypatch):
    from src import db_setup
    from src.utils.db_helpers import upsert_metric

    p = tmp_path / "running.db"
    monkeypatch.setattr(db_setup, "get_db_path", lambda uid=None: p)
    db_setup.init_db()
    c = sqlite3.connect(p)
    rows = [
        ("a1", "2026-09-02T07:00:00", 10000, 3000, 2),
        ("a2", "2026-09-10T07:00:00", 21000, 7000, 4),
        ("a3", "2026-08-12T07:00:00", 8000, 2400, 2),
    ]
    for sid, st, dist, dur, zone in rows:
        c.execute(
            "INSERT INTO activity_summaries (source, source_id, activity_type, start_time,"
            " distance_m, duration_sec) VALUES ('garmin', ?, 'running', ?, ?, ?)",
            (sid, st, dist, dur),
        )
        aid = c.execute("SELECT id FROM activity_summaries WHERE source_id=?", (sid,)).fetchone()[0]
        for z in range(1, 6):
            upsert_metric(c, "activity", str(aid), f"hr_zone_time_{z}", "garmin",
                          numeric_value=float(dur * (0.6 if z == zone else 0.1)))
    c.commit()
    yield c
    c.close()


def test_parse_period():
    assert sp._parse_period("2026-09")["scope"] == "month"
    assert sp._parse_period("2026-W39")["scope"] == "week"
    for bad in ("", "2026-13", "2026-W54", "xx"):
        with pytest.raises(ValueError):
            sp._parse_period(bad)


def test_date_ranges():
    assert sp._month_date_range(2026, 2) == ("2026-02-01", "2026-02-28")
    start, end = sp._week_date_range(2026, 39)
    assert start < end


def test_month_story(conn):
    r = ss.get_story(conn, "2026-09")
    assert r["period"]["id"] == "2026-09" and r["paragraph"]
    assert r["intensity"]["status"] == "ok"
    assert len(r["key_sessions"]) >= 1
    assert r["compare"] is not None


def test_empty_month_does_not_raise(conn):
    r = ss.get_story(conn, "2020-01")
    assert r["period"]["id"] == "2020-01" and r["key_sessions"] == []


def test_intensity_insufficient_without_zones(conn):
    conn.execute("DELETE FROM metric_store WHERE metric_name LIKE 'hr_zone_time_%'")
    conn.commit()
    assert ss.get_story(conn, "2026-09")["intensity"]["status"] == "insufficient"


def test_block_without_active_plan_raises(conn):
    with pytest.raises(ValueError):
        ss.get_story(conn, "b-1-build")


def test_block_dates_follow_phase_weeks(conn, monkeypatch):
    from types import SimpleNamespace as W

    from src.training import goals, planner_config, planner_schedule

    monkeypatch.setattr(goals, "get_active_goal", lambda c: {
        "distance_km": 42.195, "distance_label": "full", "race_date": "2026-11-22", "plan_weeks": 4})
    monkeypatch.setattr(planner_config, "get_vdot_adj", lambda c: 50.0)
    sched = [W(phase="base"), W(phase="build"), W(phase="build"), W(phase="taper")]
    monkeypatch.setattr(planner_schedule, "schedule_for_goal", lambda *a: sched)
    # 대회 주 월요일 11/16 - 3주 = 10/26 시작
    assert sp._get_block_dates(conn, "1", "build") == ("2026-11-02", "2026-11-15")
    with pytest.raises(ValueError):
        sp._get_block_dates(conn, "1", "peak")


def test_route(conn, monkeypatch, tmp_path):
    from flask import Flask

    import src.api.routes_story as rs
    from src.api import api_bp

    monkeypatch.setattr(rs, "db_path", lambda: tmp_path / "running.db")
    monkeypatch.setattr(rs, "get_current_user_id", lambda: "u")
    monkeypatch.setattr(rs, "load_config", lambda user_id=None: {})
    app = Flask(__name__)
    app.register_blueprint(api_bp)
    with app.test_client() as c:
        ok = c.get("/api/v1/library/story/2026-09")
        assert ok.status_code == 200 and ok.get_json()["data"]["period"]["id"] == "2026-09"
        bad = c.get("/api/v1/library/story/zzz")
        assert bad.status_code == 400 and bad.get_json()["error"]["code"] == "INVALID_PERIOD"


def test_week_story_does_not_raise(conn):
    """M-01 회귀: 주 모드가 월 분기 변수(prev_year)를 참조해 500 나던 문제."""
    r = ss.get_story(conn, "2026-W37")
    assert r["period"]["prev"] == "2026-W36"
    assert r["period"]["next"] == "2026-W38"
    assert r["compare"][0]["key"] == "distance"


def test_week_neighbors_cross_iso_year():
    """연말 경계: ISO 연도로 넘긴다(2026 은 53주, 2025 는 52주)."""
    assert sp.week_neighbors(2026, 1) == ("2025-W52", "2026-W02")
    assert sp.week_neighbors(2026, 53) == ("2026-W52", "2027-W01")
    assert sp.iso_weeks_in_year(2025) == 52
    with pytest.raises(ValueError):
        sp._parse_period("2025-W53")


def test_week_story_year_boundary_and_future_next(conn):
    r = ss.get_story(conn, "2027-W01")
    assert r["period"]["prev"] == "2026-W53"
    assert r["period"]["next"] is None  # 아직 오지 않은 주는 링크 없음


def test_month_milestones_capped_per_type(conn):
    for d in range(1, 7):
        conn.execute("INSERT INTO milestones(type, date, title) VALUES ('goal_changed', ?, '목표 수정: A')",
                     (f"2026-09-{20 + d:02d}",))
    conn.execute("INSERT INTO milestones(type, date, title) VALUES ('distance_threshold', '2026-09-02', '누적 100km 돌파')")
    types = [m["type"] for m in ss.get_story(conn, "2026-09")["milestones"]]
    assert types == ["goal_changed", "goal_changed", "distance_threshold"]   # 종류별 2건 상한(ADR-057)


def test_chips_carry_link_targets(conn):
    """CTL 칩은 slug, 최장 칩은 최장 활동 id 를 싣는다(링크 근거)."""
    s = ss.get_story(conn, "2026-09")
    longest = next(c for c in s["chips"] if c["label"].startswith("최장"))
    aid = conn.execute("SELECT id FROM activity_summaries WHERE source_id='a2'").fetchone()[0]
    assert longest["activity_id"] == aid and longest["slug"] is None
    assert all("slug" in c and "activity_id" in c for c in s["chips"])
    assert all(c["slug"] == "ctl" for c in s["chips"] if c["label"].startswith("CTL"))


def test_compare_range_and_zone_basis(conn):
    """AUD-4bf512 — 비교 행의 목록 범위와 강도 분포 존 출처·활동 수."""
    aid = conn.execute(
        "INSERT INTO activity_summaries (source, source_id, name, activity_type, start_time, distance_m, duration_sec)"
        " VALUES ('intervals', 'z1', 'Run', 'running', '2025-03-05T07:00:00', 10000, 3600)").lastrowid
    conn.execute("INSERT INTO metric_store (scope_type, scope_id, metric_name, json_value, provider, is_primary)"
                 " VALUES ('activity', ?, 'hr_zones_detail', '[600,600,1200,600,600]', 'intervals', 1)", (str(aid),))
    story = ss.build_story(conn, "2025-03")
    assert story["compare"][0]["range"] == {"from": "2025-03-01", "to": "2025-03-31",
                                            "prev_from": "2025-02-01", "prev_to": "2025-02-28"}
    assert story["intensity"]["activities"] == 1
    assert story["intensity"]["zone_basis"] == [{"provider": "intervals", "basis": "intervals_zones"}]
