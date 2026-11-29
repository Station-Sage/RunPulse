"""queue_state 상태 저장소 + queue.py external 오버레이 테스트.

검증: (1) 상태 파일 누락·파손은 빈 상태로 폴백하지 않고 StateError (2) update 는 병합 기록하고 .bak 를 남김
(3) external 선언이 없으면 기존 동작(메타에 stage 기록) 그대로 (4) external 이면 stage 는 상태 파일에,
메타는 정의만 (5) 상태 레코드가 없으면 메타 값을 시드로 읽는다.
"""
from __future__ import annotations

import json

import pytest

from scripts.autopilot import queue, queue_state

EXTERNAL = "<!-- autopilot-state: external -->\n"


def _backlog(path, external: bool):
    body = (EXTERNAL if external else "") + (
        "- **[Y]** 설명\n"
        '  <!-- autopilot: {"stage":"queued","mode":"auto","attempts":0,"deps":[]} -->\n'
    )
    path.write_text(body, encoding="utf-8")
    return path


class TestLoad:
    def test_missing_file_raises_not_empty(self, tmp_path):
        with pytest.raises(queue_state.StateError):
            queue_state.load(tmp_path / "queue_state.json")

    def test_corrupt_file_raises(self, tmp_path):
        p = tmp_path / "queue_state.json"
        p.write_text("{not json", encoding="utf-8")
        with pytest.raises(queue_state.StateError):
            queue_state.load(p)

    def test_wrong_version_raises(self, tmp_path):
        p = tmp_path / "queue_state.json"
        p.write_text(json.dumps({"version": 99, "items": {}}), encoding="utf-8")
        with pytest.raises(queue_state.StateError):
            queue_state.load(p)


class TestUpdate:
    def test_creates_file_and_merges_fields(self, tmp_path):
        p = tmp_path / "queue_state.json"
        queue_state.update(p, "Y", {"stage": "in_progress"})
        queue_state.update(p, "Y", {"attempts": 2})
        items = queue_state.load(p)
        assert items["Y"] == {"stage": "in_progress", "attempts": 2}

    def test_keeps_backup_of_previous_file(self, tmp_path):
        p = tmp_path / "queue_state.json"
        queue_state.update(p, "Y", {"stage": "queued"})
        queue_state.update(p, "Y", {"stage": "done"})
        bak = json.loads((tmp_path / "queue_state.json.bak").read_text(encoding="utf-8"))
        assert bak["items"]["Y"]["stage"] == "queued"

    def test_refuses_to_overwrite_corrupt_file(self, tmp_path):
        p = tmp_path / "queue_state.json"
        p.write_text("garbage", encoding="utf-8")
        with pytest.raises(queue_state.StateError):
            queue_state.update(p, "Y", {"stage": "done"})
        assert p.read_text(encoding="utf-8") == "garbage"


class TestDeclaresExternal:
    def test_detects_declaration(self, tmp_path):
        assert queue_state.declares_external(_backlog(tmp_path / "B.md", external=True))

    def test_absent_declaration_is_false(self, tmp_path):
        assert not queue_state.declares_external(_backlog(tmp_path / "B.md", external=False))


class TestNonExternalUnchanged:
    def test_update_writes_stage_into_meta(self, tmp_path):
        p = _backlog(tmp_path / "B.md", external=False)
        queue.update_item(p, "Y", stage="in_progress", attempts=1)
        assert queue.parse(p)[0].stage == "in_progress"
        assert not (tmp_path / "queue_state.json").exists()


class TestExternalOverlay:
    def test_stage_goes_to_state_file_not_meta(self, tmp_path):
        p = _backlog(tmp_path / "B.md", external=True)
        queue.update_item(p, "Y", stage="in_progress", attempts=1)
        assert '"stage"' not in p.read_text(encoding="utf-8").split("autopilot:")[1].split("-->")[0]
        assert queue_state.load(tmp_path / "queue_state.json")["Y"]["stage"] == "in_progress"
        item = queue.parse(p)[0]
        assert item.stage == "in_progress" and item.attempts == 1

    def test_seed_from_meta_when_no_state_record(self, tmp_path):
        p = _backlog(tmp_path / "B.md", external=True)
        (tmp_path / "queue_state.json").write_text(
            json.dumps({"version": 1, "items": {"OTHER": {"stage": "done"}}}), encoding="utf-8")
        assert queue.parse(p)[0].stage == "queued"

    def test_missing_state_file_fails_closed(self, tmp_path):
        p = _backlog(tmp_path / "B.md", external=True)
        with pytest.raises(queue_state.StateError):
            queue.parse(p)
