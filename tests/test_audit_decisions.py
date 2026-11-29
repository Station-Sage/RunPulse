"""A2 — 구조화 결정함(pending_decisions.json) build/append/choose."""
from scripts.audit import decisions

F = {"kind": "tap"}
D = {"why": "교차 검토 disagree", "design": {"summary": "s", "recommendation": "A",
     "options": [{"name": "x", "pros": "p", "cons": "c"}, {"name": "y"}]}}


def test_build_fields():
    r = decisions.build("AUD-1", F, D)
    assert r["status"] == "open" and [o["key"] for o in r["options"]] == ["A", "B"] and r["revert"]


def test_append_dedup_and_load(tmp_path):
    p = tmp_path / "d.json"
    r = decisions.build("AUD-1", F, D)
    decisions.append([r], p)
    decisions.append([r], p)
    assert len(decisions.load(p)) == 1
    # 카드는 경로 옆 queue_state.json 에 모인다 — 다른 폴더는 독립적으로 비어 있어야 한다
    empty_dir = tmp_path / "empty"
    assert decisions.load(empty_dir / "d.json") == []


def test_choose(tmp_path):
    p = tmp_path / "d.json"
    decisions.append([decisions.build("AUD-1", F, D)], p)
    assert decisions.choose("AUD-1", "A", p)["status"] == "chosen"
    assert decisions.choose("AUD-1", "redo", p)["status"] == "redo"
    assert decisions.choose("nope", "A", p) is None


def test_build_fallback_fills_summary_and_default_options():
    f = {"kind": "tap", "impact": "작은 버튼", "fix": "패딩", "perspective": "ui", "cells": ["a|b|390"]}
    r = decisions.build("AUD-2", f, {"tier": "user", "why": "등급 분류 미사용", "design": {}})
    assert r["summary"] == "tap: 작은 버튼"
    assert [o["key"] for o in r["options"]] == ["A", "B"] and r["options"][1]["name"] == "보류·무시"
    assert r["finding"]["perspective"] == "ui" and r["finding"]["cells"] == ["a|b|390"]


def test_tests_do_not_touch_live_decisions_store():
    from pathlib import Path
    assert decisions.DECISIONS_PATH != Path(".claude/autopilot/pending_decisions.json")


def test_cards_stored_in_queue_state_decisions_key(tmp_path):
    import json
    p = tmp_path / "d.json"
    decisions.append([decisions.build("AUD-2", F, D)], p)
    raw = json.loads((tmp_path / "queue_state.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in raw["decisions"]] == ["AUD-2"]
    assert not (tmp_path / "d.json").exists()  # 옛 파일을 새로 쓰지 않는다


def test_corrupt_state_file_fails_closed(tmp_path):
    import pytest
    from scripts.autopilot.queue_state import StateError
    (tmp_path / "queue_state.json").write_text("{broken", encoding="utf-8")
    with pytest.raises(StateError):
        decisions.load(tmp_path / "d.json")
    with pytest.raises(StateError):
        decisions.append([decisions.build("AUD-3", F, D)], tmp_path / "d.json")
    assert (tmp_path / "queue_state.json").read_text(encoding="utf-8") == "{broken"


def test_save_note_keeps_items_section(tmp_path):
    from scripts.autopilot import queue_state
    p = tmp_path / "d.json"
    queue_state.update(tmp_path / "queue_state.json", "Z", {"stage": "queued"})
    decisions.append([decisions.build("AUD-4", F, D)], p)
    assert decisions.save_note("AUD-4", "메모", p)["text"] == "메모"
    assert queue_state.load(tmp_path / "queue_state.json")["Z"]["stage"] == "queued"
