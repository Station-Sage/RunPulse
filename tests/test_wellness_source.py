"""웰니스 값 출처 기록 — 실제로 쓴 값만, 쓰기 경로별(ADR-073)."""
import sqlite3
from unittest.mock import MagicMock, patch

from src.services.input_provenance import input_sources
from src.services.wellness_day import build_day
from src.sync import intervals_wellness_sync
from src.sync.garmin_daily_extensions import sync_daily_user_summary, sync_daily_weigh_ins
from src.sync.reprocess import _clear_derived_data
from src.utils.db_helpers import upsert_daily_wellness, upsert_metric
from src.utils.wellness_source import providers_for, record

DAY = "2026-10-01"


def _row(conn, col):
    return conn.execute(f"SELECT {col} FROM daily_wellness WHERE date=?", (DAY,)).fetchone()[0]


def test_fill_only_keeps_existing_source(db_conn):
    upsert_daily_wellness(db_conn, {"date": DAY, "resting_hr": 50, "steps": None}, provider="garmin")
    upsert_daily_wellness(db_conn, {"date": DAY, "resting_hr": 55, "steps": 100}, provider="intervals")
    assert _row(db_conn, "resting_hr") == 50
    assert providers_for(db_conn, DAY) == {"resting_hr": "garmin", "steps": "intervals"}


def test_overwrite_changes_source_only_on_write(db_conn):
    upsert_daily_wellness(db_conn, {"date": DAY, "resting_hr": 50, "steps": 10}, provider="intervals")
    upsert_daily_wellness(db_conn, {"date": DAY, "resting_hr": 50, "steps": 20}, overwrite=True, provider="garmin")
    assert providers_for(db_conn, DAY) == {"resting_hr": "intervals", "steps": "garmin"}


def test_write_without_provider_clears_stale_source(db_conn):
    upsert_daily_wellness(db_conn, {"date": DAY, "steps": 10}, provider="garmin")
    upsert_daily_wellness(db_conn, {"date": DAY, "steps": 20}, overwrite=True)
    assert providers_for(db_conn, DAY) == {}


def test_intervals_live_sync_records_non_null_only(db_conn):
    upsert_daily_wellness(db_conn, {"date": DAY, "steps": 10, "resting_hr": 50}, provider="garmin")
    entry = {"id": DAY, "restingHR": 52, "avgStress": 30}
    with patch.object(intervals_wellness_sync.api, "get", return_value=[entry]), \
            patch.object(intervals_wellness_sync, "base_url", return_value="x"), \
            patch.object(intervals_wellness_sync, "auth", return_value=None):
        intervals_wellness_sync.sync_wellness({}, db_conn, 1)
    assert (_row(db_conn, "resting_hr"), _row(db_conn, "avg_stress"), _row(db_conn, "steps")) == (52, 30, 10)
    assert providers_for(db_conn, DAY) == {"resting_hr": "intervals", "avg_stress": "intervals", "steps": "garmin"}


def test_user_summary_steps_fill_records_only_when_filled(db_conn):
    upsert_daily_wellness(db_conn, {"date": DAY, "resting_hr": 50}, provider="intervals")
    client = MagicMock()
    client.get_user_summary.return_value = {"totalSteps": 900}
    sync_daily_user_summary(db_conn, client, DAY)
    assert providers_for(db_conn, DAY)["steps"] == "garmin"
    record(db_conn, DAY, ["steps"], "intervals")
    sync_daily_user_summary(db_conn, client, DAY)
    assert providers_for(db_conn, DAY)["steps"] == "intervals"


def test_weigh_in_is_saved(db_conn):
    """회귀: 없는 source 컬럼 조건 때문에 체중이 저장되지 않았다."""
    client = MagicMock()
    client.get_daily_weigh_ins.return_value = {"dateWeightList": [{"weight": 70500}]}
    sync_daily_weigh_ins(db_conn, client, DAY)
    assert _row(db_conn, "weight_kg") == 70.5
    assert providers_for(db_conn, DAY) == {"weight_kg": "garmin"}


def test_api_and_gauge_inputs_expose_source(db_conn):
    db_conn.row_factory = sqlite3.Row
    upsert_daily_wellness(db_conn, {"date": DAY, "sleep_score": 80}, provider="garmin")
    assert build_day(db_conn, DAY, DAY)["providers"] == {"sleep_score": "garmin"}
    upsert_metric(db_conn, "daily", DAY, "utrs", "runpulse:formula_v1", numeric_value=70, category="rp")
    assert {s["key"]: s["provider"] for s in input_sources(db_conn, DAY, "utrs")}["sleep"] == "garmin"


def test_reprocess_clear_removes_sources(db_conn):
    upsert_daily_wellness(db_conn, {"date": DAY, "steps": 10}, provider="garmin")
    _clear_derived_data(db_conn, None)
    assert providers_for(db_conn, DAY) == {}


def test_unmigrated_db_is_noop():
    c = sqlite3.connect(":memory:")
    record(c, DAY, ["steps"], "garmin")
    assert providers_for(c, DAY) == {}
