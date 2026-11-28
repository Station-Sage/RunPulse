"""개발 단계의 변경 집합 승격 — 배치 실행은 항목 여러 개의 stage 를 한 번에 바꾸므로 앵커 1개가 아니라
develop 호출 전후로 stage 가 바뀐 항목 전부를 본다(배치 2·3번째 항목이 review 에 머물며 영원히 멈추는 것을 막는다).
"""
from __future__ import annotations

from pathlib import Path

from scripts.audit import progress
from scripts.autopilot import queue


def snapshot(path: Path) -> dict[str, str]:
    """자동 모드 항목의 현재 stage 스냅샷(develop 호출 직전에 찍는다)."""
    return {it.item_id: it.stage for it in queue.parse(path) if it.mode == "auto"}


def changed(path: Path, before: dict[str, str]) -> list[queue.QueueItem]:
    """스냅샷 이후 stage 가 바뀐 자동 모드 항목 목록."""
    return [it for it in queue.parse(path) if it.mode == "auto" and before.get(it.item_id) != it.stage]


def failed(path: Path, before: dict[str, str]) -> list[queue.QueueItem]:
    """이번 호출에서 failed 로 바뀐 항목 목록(항목 단위 실패·시스템 실패 판정에 쓴다)."""
    return [it for it in changed(path, before) if it.stage == "failed"]


def finish(st: dict, path: Path, iid: str, label: str) -> str:
    """검증을 통과한 단위 하나를 done 으로 승격하고 라운드 카운터를 올린다. 결과 한 줄을 돌려준다."""
    queue.update_item(path, iid, stage="done")
    progress.event("unit_end", round=st["round"], unit=iid, result="done")
    st.update(phase="develop", unit=None, units_done=st["units_done"] + 1, fails=0)
    return f"{iid} {label} → done"


def promote_review(st: dict, path: Path, before: dict[str, str]) -> list[str]:
    """이번 호출에서 review 에 도달한 항목 전부를 done 으로 승격한다. 결과 줄 목록을 돌려준다."""
    ids = [it.item_id for it in changed(path, before) if it.stage == "review"]
    return [finish(st, path, iid, "개발 완료·검증 통과") for iid in ids]
