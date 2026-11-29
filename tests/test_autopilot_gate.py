"""tests/test_autopilot_gate.py — gate.check()의 ignore_budget 옵션 테스트."""
from __future__ import annotations

import time

from scripts.autopilot import gate, ledger, settings


def _write_ledger(tmp_path, monkeypatch, entries: list[dict]) -> None:
    ledger_path = tmp_path / "ledger.jsonl"
    monkeypatch.setattr(settings, "LEDGER_PATH", ledger_path)
    monkeypatch.setattr(settings, "STOP_PATH", tmp_path / "STOP")
    monkeypatch.setattr(settings, "PAUSE_PATH", tmp_path / "PAUSE")
    for e in entries:
        ledger.append(e)


def test_ignore_budget_false_blocks_when_over_daily_cap(tmp_path, monkeypatch):
    _write_ledger(tmp_path, monkeypatch, [
        {"ts": time.time(), "cost_usd": 1, "outcome": "success",
         "rate_limit": {"rateLimitType": "five_hour", "utilization": 0.95, "resetsAt": time.time() + 3600}},
    ])
    result = gate.check(ignore_night_window=True, ignore_idle=True, ignore_budget=False)
    assert result.allowed is False
    assert "세션" in result.reason


def test_ignore_budget_true_skips_budget_check(tmp_path, monkeypatch):
    _write_ledger(tmp_path, monkeypatch, [
        {"ts": time.time(), "cost_usd": settings.WEEKLY_MAX_USD + 1, "outcome": "success"},
    ])
    result = gate.check(ignore_night_window=True, ignore_idle=True, ignore_budget=True)
    assert result.allowed is True


def test_idle_check_sees_both_app_and_console_sessions(tmp_path, monkeypatch):
    app, console = tmp_path / "app", tmp_path / "console"
    monkeypatch.setattr(gate, "_LIVE_SESSIONS_DIRS", (app, console))
    assert gate._check_idle() is None
    console.mkdir()
    (console / "s.jsonl").write_text("{}")
    result = gate._check_idle()
    assert result is not None and result.allowed is False
