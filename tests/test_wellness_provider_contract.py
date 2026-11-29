"""tests/test_wellness_provider_contract.py — 웰니스 응답의 provider(출처) 계약.

metric_store 기반 카드는 행마다 provider 를 내려준다(출처 배지의 입력).
daily_wellness 코어 값의 출처 필드는 DECISIONS.md [AUD-10007c] 결정 대기라 여기서 고정하지 않는다.
"""
from src.services.wellness_service import get_wellness_detail

DATE = "2026-04-03"

_INSERT = (
    "INSERT INTO metric_store"
    " (scope_type, scope_id, metric_name, category, provider, numeric_value, is_primary)"
    " VALUES ('daily', ?, ?, ?, ?, ?, ?)"
)


def test_every_metric_entry_carries_provider(db_conn):
    db_conn.executemany(_INSERT, [
        (DATE, "hrv_rmssd", "hr", "garmin", 42.0, 1),
        (DATE, "sleep_rem_pct", "sleep", "intervals", 22.5, 1),
        (DATE, "stress_high_pct", "stress", "runalyze", 8.0, 1),
    ])
    db_conn.commit()
    res = get_wellness_detail(db_conn, DATE)
    entries = [e for rows in res["metrics_by_category"].values() for e in rows]
    assert {e["metric_name"]: e["provider"] for e in entries} == {
        "hrv_rmssd": "garmin",
        "sleep_rem_pct": "intervals",
        "stress_high_pct": "runalyze",
    }


def test_non_primary_provider_not_exposed(db_conn):
    db_conn.executemany(_INSERT, [
        (DATE, "hrv_rmssd", "hr", "garmin", 42.0, 1),
        (DATE, "hrv_rmssd", "hr", "intervals", 40.0, 0),
    ])
    db_conn.commit()
    hr = get_wellness_detail(db_conn, DATE)["metrics_by_category"]["hr"]
    assert [e["provider"] for e in hr] == ["garmin"]
