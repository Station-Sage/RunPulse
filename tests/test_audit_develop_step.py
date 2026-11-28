"""develop_step — 배치 실행의 변경 집합 승격(앵커 1개가 아니라 stage 가 바뀐 항목 전부)."""
import json

from scripts.audit import develop_step, loop, progress
from scripts.autopilot import notify, pacing, queue


def _backlog(tmp_path, ids, stage="queued", kind="code"):
    p = tmp_path / "B.md"
    lines = []
    for i in ids:
        meta = {"stage": stage, "mode": "auto", "attempts": 0, "deps": [], "kind": kind}
        lines.append(f"- **[{i}]** 단위 {i}\n  <!-- autopilot: {json.dumps(meta)} -->\n")
    p.write_text("".join(lines), encoding="utf-8")
    return p


def _st(**kw):
    return {**loop._INIT, "phase": "develop", **kw}


def _quiet(monkeypatch):
    monkeypatch.setattr(notify, "send", lambda t: True)
    monkeypatch.setattr(progress, "event", lambda *a, **k: None)
    monkeypatch.setattr(progress, "mark", lambda *a, **k: "")
    monkeypatch.setattr(pacing, "check", lambda n: type("P", (), {"allowed": True, "reason": ""})())


def _stages(p):
    return {i.item_id: i.stage for i in queue.parse(p)}


def test_snapshot_and_changed_only_see_auto_items(tmp_path):
    p = _backlog(tmp_path, ["A", "B"])
    before = develop_step.snapshot(p)
    assert before == {"A": "queued", "B": "queued"}
    queue.update_item(p, "B", stage="review")
    assert [i.item_id for i in develop_step.changed(p, before)] == ["B"]


def test_promote_review_marks_every_changed_item_done(tmp_path, monkeypatch):
    _quiet(monkeypatch)
    p = _backlog(tmp_path, ["A", "B", "C"])
    st = _st()
    before = develop_step.snapshot(p)
    for iid in ("A", "B"):  # 배치: 두 항목이 한 번의 develop 호출로 review 도달
        queue.update_item(p, iid, stage="review")
    done = develop_step.promote_review(st, p, before)
    assert len(done) == 2 and st["units_done"] == 2
    assert _stages(p) == {"A": "done", "B": "done", "C": "queued"}


def test_promote_review_leaves_untouched_items_alone(tmp_path, monkeypatch):
    _quiet(monkeypatch)
    p = _backlog(tmp_path, ["A", "B"], stage="review")
    st = _st()
    before = develop_step.snapshot(p)  # 이미 review 인 항목은 이번 호출에서 바뀌지 않음
    assert develop_step.promote_review(st, p, before) == []
    assert _stages(p) == {"A": "review", "B": "review"} and st["units_done"] == 0


def test_failed_lists_only_items_failed_in_this_call(tmp_path):
    p = _backlog(tmp_path, ["A", "B"])
    queue.update_item(p, "A", stage="failed", fail_kind="verify")  # 이전 호출에서 이미 실패한 항목
    before = develop_step.snapshot(p)
    queue.update_item(p, "B", stage="failed", fail_kind="verify")  # 이번 호출에서 새로 실패
    bad = develop_step.failed(p, before)
    assert [i.item_id for i in bad] == ["B"]


def test_loop_batch_two_reviews_both_done_in_one_step(tmp_path, monkeypatch):
    """회귀: 배치의 2·3번째 항목이 review 에 머물며 영원히 멈추던 문제 — 한 step 에 전부 done."""
    _quiet(monkeypatch)
    p = _backlog(tmp_path, ["A", "B"])
    st = _st()

    def batch_develop():
        queue.update_item(p, "A", stage="review")
        queue.update_item(p, "B", stage="review")
        return 0

    r = loop.step(st, path=p, act={"develop": batch_develop})
    assert _stages(p) == {"A": "done", "B": "done"}
    assert st["units_done"] == 2 and st["phase"] == "develop" and "done" in r


def test_loop_batch_item_level_failure_does_not_halt(tmp_path, monkeypatch):
    _quiet(monkeypatch)
    p = _backlog(tmp_path, ["A", "B"])
    st = _st()

    def batch_develop():
        queue.update_item(p, "A", stage="review")
        queue.update_item(p, "B", stage="failed", fail_kind="verify")
        return 0

    r = loop.step(st, path=p, act={"develop": batch_develop})
    assert _stages(p)["A"] == "done" and st["phase"] == "develop" and st["fails"] == 0
    assert "B" in r and "done" in r


def test_loop_batch_systemic_failure_still_halts(tmp_path, monkeypatch):
    _quiet(monkeypatch)
    p = _backlog(tmp_path, ["A", "B"])
    st = _st()

    def batch_develop():
        queue.update_item(p, "B", stage="failed", fail_kind="exec")
        return 0

    loop.step(st, path=p, act={"develop": batch_develop})
    assert st["phase"] == "develop" and st["fails"] == 1  # 한 번은 집계, FAIL_LIMIT 까지 정지 안 함
    for _ in range(loop.FAIL_LIMIT - 1):
        queue.update_item(p, "B", stage="queued")
        loop.step(st, path=p, act={"develop": batch_develop})
    assert st["phase"] == "halted"


def test_single_item_path_unchanged_for_review(tmp_path, monkeypatch):
    _quiet(monkeypatch)
    p = _backlog(tmp_path, ["U1"])
    st = _st()
    r = loop.step(st, path=p, act={"develop": lambda: queue.update_item(p, "U1", stage="review") or 0})
    assert r == "U1 개발 완료·검증 통과 → done"
