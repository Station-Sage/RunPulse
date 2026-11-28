"""scripts/autopilot/run_batch.py — 배치 1회 실행의 항목별 판정(임시 git repo, claude 호출은 가짜).

검증: (a) 커밋+verify 통과 → review, (b) DECISIONS 섹션 → needs_decision,
(c) 커밋도 섹션도 없음 → queued·attempts 불변, (d) 아무것도 못 끝냈으면 실패 집계,
(e) 미도달 항목이 있으면 미커밋 잔여물 자동 커밋 보류.
"""
from __future__ import annotations

import subprocess

import pytest

from scripts.audit import decisions, progress
from scripts.autopilot import ledger, leftovers, notify, queue, run_batch, run_unit, settings, size_followup, trailers

DECISIONS_REL = "v0.3/data/phase-7-ui-renewal/DECISIONS.md"


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-b", "autopilot/phase7")
    _git(tmp_path, "config", "user.email", "a@b.c")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "x.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "v0.3/data/phase-7-ui-renewal").mkdir(parents=True)
    (tmp_path / DECISIONS_REL).write_text("# DECISIONS\n", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-m", "base")

    queue_path = tmp_path / "BACKLOG.md"
    monkeypatch.setattr(settings, "WORKTREE_DIR", tmp_path)
    monkeypatch.setattr(settings, "QUEUE_PATH", queue_path)
    monkeypatch.setattr(settings, "STOP_PATH", tmp_path / "no_stop")
    # 외부 부작용 차단: 원장·진행 로그·알림·트레일러 정리·분할 후속
    monkeypatch.setattr(ledger, "append", lambda e: None)
    monkeypatch.setattr(progress, "mark", lambda *a, **k: "")
    monkeypatch.setattr(progress, "event", lambda *a, **k: None)
    monkeypatch.setattr(notify, "send", lambda *a, **k: True)
    monkeypatch.setattr(trailers, "scrub_range", lambda *a, **k: 0)
    monkeypatch.setattr(size_followup, "append_followups", lambda *a, **k: [])
    monkeypatch.setattr(decisions, "append", lambda *a, **k: None)
    monkeypatch.setattr(run_unit, "_timed_verify", lambda item: (True, ""))
    return tmp_path


def _items(ids, attempts=0):
    return [queue.QueueItem(item_id=i, text=f"설명 {i}", kind="code", scope=["x.py"],
                            verify=["true"], attempts=attempts) for i in ids]


def _outcome(kind="success"):
    return {"outcome": kind, "cost_usd": 0.5, "duration_s": 1.0}


def _fake_claude(monkeypatch, behave, calls):
    def fake(cmd, timeout, label):
        calls.append(label)
        behave()
        return _outcome()
    monkeypatch.setattr(run_batch, "_run_claude_batch", fake)


def _write_backlog(repo, ids, attempts=0):
    lines = []
    for i in ids:
        meta = ('{"stage": "in_progress", "mode": "auto", "attempts": %d, "deps": [], "kind": "code", '
                '"scope": ["x.py"], "verify": ["true"]}') % attempts
        lines.append(f"- **[{i}]** 설명 {i}\n  <!-- autopilot: {meta} -->\n")
    (repo / "BACKLOG.md").write_text("".join(lines), encoding="utf-8")


def _stages(repo):
    return {it.item_id: (it.stage, it.attempts) for it in queue.parse(repo / "BACKLOG.md")}


def _commit(repo, msg):
    (repo / "x.py").write_text(f"x = {len(msg)}\n", encoding="utf-8")
    _git(repo, "add", "x.py")
    _git(repo, "commit", "-m", msg)


def _head(repo):
    return _git(repo, "rev-parse", "HEAD")


def test_committed_item_goes_review_and_unreached_stays_queued(repo, monkeypatch):
    _write_backlog(repo, ["AUD-1", "AUD-2"], attempts=1)
    pre = _head(repo)
    _fake_claude(monkeypatch, lambda: _commit(repo, "feat: AUD-1 — 처리"), [])
    monkeypatch.setattr(run_unit, "_timed_verify", lambda item: (True, ""))
    assert run_batch.execute(_items(["AUD-1", "AUD-2"], attempts=1), pre) == 0
    st = _stages(repo)
    assert st["AUD-1"] == ("review", 1)
    assert st["AUD-2"] == ("queued", 1)  # 도달 못함 — 시도 횟수 불변


def test_decision_section_makes_needs_decision(repo, monkeypatch):
    _write_backlog(repo, ["AUD-1", "AUD-2"])
    pre = _head(repo)

    def behave():
        (repo / DECISIONS_REL).write_text(
            "# DECISIONS\n\n## [AUD-2] 질문\n- **배경**: 확인 필요\n- **선택지**:\n  1. A\n  2. B\n", encoding="utf-8")
        _git(repo, "add", DECISIONS_REL)
        _git(repo, "commit", "-m", "docs: AUD-2 질문")
    _fake_claude(monkeypatch, behave, [])
    run_batch.execute(_items(["AUD-1", "AUD-2"]), pre)
    st = _stages(repo)
    assert st["AUD-2"][0] == "needs_decision"
    assert st["AUD-1"][0] == "queued"


def test_nothing_reached_on_failed_run_counts_attempt_and_fails_on_second(repo, monkeypatch):
    _write_backlog(repo, ["AUD-1", "AUD-2"], attempts=1)
    pre = _head(repo)
    monkeypatch.setattr(run_batch, "_run_claude_batch", lambda cmd, timeout, label: _outcome("error"))
    run_batch.execute(_items(["AUD-1", "AUD-2"], attempts=1), pre)
    st = _stages(repo)
    assert st["AUD-1"][0] == "failed"  # 첫 항목에 exec 실패 집계(attempts+1 >= 2)
    assert st["AUD-2"] == ("queued", 1)


def test_nothing_reached_first_failure_only_requeues(repo, monkeypatch):
    _write_backlog(repo, ["AUD-1", "AUD-2"], attempts=0)
    pre = _head(repo)
    monkeypatch.setattr(run_batch, "_run_claude_batch", lambda cmd, timeout, label: _outcome("error"))
    run_batch.execute(_items(["AUD-1", "AUD-2"]), pre)
    assert _stages(repo) == {"AUD-1": ("queued", 0), "AUD-2": ("queued", 0)}


def test_success_without_any_progress_is_not_retried_forever(repo, monkeypatch):
    _write_backlog(repo, ["AUD-1", "AUD-2"], attempts=1)
    pre = _head(repo)
    monkeypatch.setattr(run_batch, "_run_claude_batch", lambda cmd, timeout, label: _outcome("success"))
    run_batch.execute(_items(["AUD-1", "AUD-2"], attempts=1), pre)
    assert _stages(repo)["AUD-1"][0] == "failed"


def test_leftover_commit_skipped_when_some_item_unreached(repo, monkeypatch):
    _write_backlog(repo, ["AUD-1", "AUD-2"])
    pre = _head(repo)
    called = []
    monkeypatch.setattr(leftovers, "commit_leftovers", lambda it, cwd: called.append(it.item_id) or "")
    _fake_claude(monkeypatch, lambda: _commit(repo, "feat: AUD-1 — 처리"), [])
    run_batch.execute(_items(["AUD-1", "AUD-2"]), pre)
    assert called == []  # AUD-2 가 미도달 → 자동 커밋 보류
