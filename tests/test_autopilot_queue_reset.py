"""queue_reset — 실패·결정 대기 항목을 queued 로 되돌리고 실행 이력만 비우는지 검증."""
from __future__ import annotations

from scripts.autopilot import queue, queue_reset


def _backlog(path):
    path.write_text(
        "- **[R]** 설명\n"
        '  <!-- autopilot: {"stage":"failed","mode":"auto","attempts":2,"deps":["D0"],'
        '"kind":"code","scope":["src/a.py"],"verify":["true"],'
        '"fail_kind":"verify","fail_reason":"boom","asks":1,"answered":["X"]} -->\n',
        encoding="utf-8",
    )
    return path


def test_reset_clears_history_and_keeps_definition(tmp_path):
    p = _backlog(tmp_path / "B.md")
    assert queue_reset.reset(p, "R") == ""
    it = queue.parse(p)[0]
    assert it.stage == "queued" and it.attempts == 0
    assert it.fail_kind == "" and it.fail_reason == "" and it.asks == 0 and it.answered == []
    assert it.deps == ["D0"] and it.scope == ["src/a.py"] and it.verify == ["true"] and it.kind == "code"


def test_reset_unknown_item_reports_error(tmp_path):
    p = _backlog(tmp_path / "B.md")
    assert queue_reset.reset(p, "NOPE").startswith("항목 없음")
    assert queue.parse(p)[0].stage == "failed"


def test_main_returns_nonzero_for_unknown_item(tmp_path):
    p = _backlog(tmp_path / "B.md")
    assert queue_reset.main(["NOPE", "--path", str(p)]) == 1
    assert queue_reset.main(["R", "--path", str(p)]) == 0
