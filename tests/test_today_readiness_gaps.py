"""tests/test_today_readiness_gaps.py — 빈 게이지의 부족 입력 사유(build_readiness_gaps)."""
from src.services.today_readiness import build_readiness_gaps

DAY = "2026-04-03"


def test_empty_db_names_missing_inputs_per_gauge(db_conn):
    gaps = build_readiness_gaps(db_conn, DAY)
    assert "수면" in gaps["utrs"] and "HRV" in gaps["utrs"]
    assert "훈련 부하" in gaps["cirs"]
    assert "피로도(ATL)" in gaps["tsb"]
    assert gaps["utrs"] != gaps["tsb"]


def test_present_gauge_has_no_gap(db_conn):
    db_conn.execute(
        "INSERT INTO metric_store (scope_type, scope_id, metric_name, category, provider, numeric_value, is_primary)"
        " VALUES ('daily', ?, 'tsb', 'readiness', 'runpulse:formula_v1', -3, 1)", (DAY,))
    db_conn.commit()
    assert build_readiness_gaps(db_conn, DAY)["tsb"] is None


def test_wellness_partial_lists_only_missing(db_conn):
    db_conn.execute("INSERT INTO daily_wellness (date, sleep_score) VALUES (?, 80)", (DAY,))
    db_conn.commit()
    utrs = build_readiness_gaps(db_conn, DAY)["utrs"]
    assert "수면" not in utrs and "HRV" in utrs
