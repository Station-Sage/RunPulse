"""tests/test_today_readiness.py — 오늘 준비도 게이지 응답 계약(값·전일 대비·provider).

provider 는 현행대로 지표를 계산한 출처다. 입력(수면·HRV)별 기기 출처는
DECISIONS.md [AUD-7497cf] 결정 대기라 여기서 고정하지 않는다.
"""
from src.services.today_readiness import build_readiness

DAY = "2026-04-03"
PREV = "2026-04-02"

_INSERT = (
    "INSERT INTO metric_store"
    " (scope_type, scope_id, metric_name, category, provider, numeric_value, is_primary)"
    " VALUES ('daily', ?, ?, 'readiness', ?, ?, 1)"
)


def test_missing_metrics_are_none(db_conn):
    assert build_readiness(db_conn, DAY) == {"utrs": None, "cirs": None, "tsb": None}


def test_gauge_carries_provider_and_delta(db_conn):
    db_conn.executemany(_INSERT, [
        (DAY, "utrs", "runpulse:formula_v1", 72.0),
        (PREV, "utrs", "runpulse:formula_v1", 70.0),
        (DAY, "tsb", "runpulse:formula_v1", -5.0),
    ])
    db_conn.commit()
    res = build_readiness(db_conn, DAY)
    assert res["utrs"]["provider"] == "runpulse:formula_v1"
    assert res["utrs"]["value"] == 72.0
    assert res["utrs"]["delta_1d"] == 2.0
    assert res["tsb"]["provider"] == "runpulse:formula_v1"
    assert res["tsb"]["delta_1d"] is None
    assert res["cirs"] is None
