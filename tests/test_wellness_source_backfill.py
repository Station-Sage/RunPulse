"""출처 백필 — 값을 가진 서비스가 하나뿐일 때만, 기본 dry-run(ADR-073)."""
import json

from scripts.backfill_wellness_source import main, run_backfill
from src.utils.db_helpers import upsert_daily_wellness
from src.utils.wellness_source import providers_for, record

DAY = "2026-10-01"


def _payload(conn, source, etype, body):
    conn.execute(
        "INSERT INTO source_payloads(source, entity_type, entity_id, entity_date, payload) VALUES (?,?,?,NULL,?)",
        (source, etype, DAY, json.dumps(body)))


def _seed(conn):
    upsert_daily_wellness(conn, {"date": DAY, "resting_hr": 50, "steps": 100, "avg_stress": 20,
                                 "weight_kg": 70.0, "sleep_score": 80})
    _payload(conn, "garmin", "wellness_user_summary", {"totalSteps": 100, "restingHeartRate": 50})
    _payload(conn, "garmin", "weigh_ins_day", {"dateWeightList": [{"weight": 70000}]})
    _payload(conn, "intervals", "wellness", {"restingHR": 50, "avgStress": 20})


def test_single_source_only(db_conn):
    _seed(db_conn)
    out = run_backfill(db_conn, apply=True)
    assert providers_for(db_conn, DAY) == {"steps": "garmin", "weight_kg": "garmin", "avg_stress": "intervals"}
    assert (out["ambiguous"], out["unknown"]) == (1, 1)  # resting_hr 두 서비스, sleep_score 원본 없음


def test_dry_run_writes_nothing_and_keeps_existing(db_conn):
    _seed(db_conn)
    assert run_backfill(db_conn, apply=False)["recorded"] == {"garmin": 2, "intervals": 1}
    assert providers_for(db_conn, DAY) == {}
    record(db_conn, DAY, ["steps"], "intervals")
    run_backfill(db_conn, apply=True)
    assert providers_for(db_conn, DAY)["steps"] == "intervals"


def test_unparsable_service_skips_the_day(db_conn):
    _seed(db_conn)
    _payload(db_conn, "garmin", "wellness_sleep", ["unexpected"])
    out = run_backfill(db_conn, apply=True)
    assert out["errors"] == 1 and providers_for(db_conn, DAY) == {}


def test_cli_apply_makes_backup(tmp_path):
    import sqlite3

    from src.db_setup import create_tables
    path = tmp_path / "running.db"
    with sqlite3.connect(path) as c:
        create_tables(c)
        _seed(c)
    assert main(["--db", str(path)]) == 0
    assert not list(tmp_path.glob("*.bak-*"))
    assert main(["--db", str(path), "--apply"]) == 0
    assert len(list(tmp_path.glob("*.bak-wellness-source-*"))) == 1
