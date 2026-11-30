"""ADR-082 — 동기화 원장 정리는 import 가 아니라 앱 시작 때 한 번 한다."""
import importlib
import sqlite3
import sys

import src.sync
import src.utils.sync_jobs as sj
import src.utils.sync_jobs_maintenance as maintenance


def test_importing_bg_sync_does_not_clean_the_ledger(monkeypatch):
    calls = []
    monkeypatch.setattr(maintenance, "cleanup_stale_running_jobs", lambda: calls.append("default") or 0)
    monkeypatch.setattr(maintenance, "cleanup_stale_running_jobs_all_users", lambda: calls.append("all") or 0)
    monkeypatch.delitem(sys.modules, "src.sync.bg_sync", raising=False)
    monkeypatch.delattr(src.sync, "bg_sync", raising=False)
    importlib.import_module("src.sync.bg_sync")
    assert calls == []


def test_cleanup_on_startup_closes_leftover_jobs():
    with sj._conn() as conn:
        sj.insert_job(conn, "left", "strava", "2026-01-01", "2026-01-02", status="running")
    assert maintenance.cleanup_on_startup() == 1
    assert sj.get_job("left").status == "stopped"


def test_cleanup_on_startup_never_blocks_startup(monkeypatch):
    def locked():
        raise sqlite3.OperationalError("database is locked")

    warnings = []
    monkeypatch.setattr(maintenance, "cleanup_stale_running_jobs", locked)
    monkeypatch.setattr(maintenance.log, "warning", lambda *args: warnings.append(args))
    assert maintenance.cleanup_on_startup() == 0
    assert warnings


def test_create_app_cleans_up_once_before_auto_sync(isolated_users_root, monkeypatch):
    import src.services.export_purge as export_purge
    import src.sync.auto_sync as auto_sync

    order = []
    monkeypatch.setattr(maintenance, "cleanup_on_startup", lambda: order.append("cleanup") or 0)
    monkeypatch.setattr(auto_sync, "start", lambda config, user_id="default": order.append("auto_sync"))
    monkeypatch.setattr(export_purge, "start", lambda *args, **kwargs: None)
    from src.web.app import create_app

    create_app()
    assert order == ["cleanup", "auto_sync"]
