"""S3 이행 스크립트 — dry-run 은 파일을 쓰지 않고, apply 는 옮기며, 두 번 돌려도 같은 결과(멱등)인지 검증."""
from __future__ import annotations

import json

from scripts.autopilot import migrate_state, queue, queue_state


def _backlog(path):
    path.write_text(
        "- **[A]** 설명\n"
        '  <!-- autopilot: {"stage":"failed","mode":"auto","attempts":2,"deps":[],"fail_kind":"verify","fail_reason":"x"} -->\n'
        "- **[B]** 설명\n"
        '  <!-- autopilot: {"stage":"done","mode":"auto","attempts":0,"deps":[]} -->\n',
        encoding="utf-8",
    )
    return path


def _pending(path, cards):
    path.write_text(json.dumps(cards, ensure_ascii=False), encoding="utf-8")
    return path


def test_dry_run_plans_without_writing(tmp_path):
    b = _backlog(tmp_path / "B.md")
    pend = _pending(tmp_path / "pending.json", [{"id": "C1", "status": "open"}])
    p = migrate_state.plan(b, pend)
    assert p["items"]["A"]["stage"] == "failed" and set(p["items"]) == {"A", "B"}
    assert [c["id"] for c in p["cards"]] == ["C1"]
    assert not (tmp_path / "queue_state.json").exists()


def test_apply_moves_items_and_cards_then_is_idempotent(tmp_path):
    b = _backlog(tmp_path / "B.md")
    pend = _pending(tmp_path / "pending.json", [{"id": "C1", "status": "open"}])
    migrate_state.apply(migrate_state.plan(b, pend))
    st = tmp_path / "queue_state.json"
    assert queue_state.load(st)["A"]["fail_kind"] == "verify"
    assert [r["id"] for r in queue_state.load_decisions(st)] == ["C1"]
    second = migrate_state.plan(b, pend)
    assert second["items"] == {} and second["cards"] == []


def test_missing_pending_file_is_fine(tmp_path):
    b = _backlog(tmp_path / "B.md")
    p = migrate_state.plan(b, tmp_path / "none.json")
    assert p["cards"] == [] and len(p["items"]) == 2


def test_broken_pending_file_fails_closed(tmp_path):
    import pytest
    b = _backlog(tmp_path / "B.md")
    pend = tmp_path / "pending.json"
    pend.write_text("{bad", encoding="utf-8")
    with pytest.raises(queue_state.StateError):
        migrate_state.plan(b, pend)


def test_main_defaults_to_dry_run(tmp_path, capsys):
    b = _backlog(tmp_path / "B.md")
    rc = migrate_state.main(["--backlog", str(b), "--pending", str(tmp_path / "none.json")])
    assert rc == 0 and "[dry-run]" in capsys.readouterr().out
    assert not (tmp_path / "queue_state.json").exists()
    assert queue.parse(b)[0].stage == "failed"
