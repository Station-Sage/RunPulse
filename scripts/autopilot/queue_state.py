"""큐 런타임 상태 저장소 — BACKLOG.md 의 정의(mode·deps·scope·verify 등)와 분리된 상태를 담는다.

파일 구조(queue_state.json, version 1):
  {"version": 1, "items": {항목id: {stage, attempts, fail_kind, ...}}, "decisions": [결정 카드 레코드...]}

위치: 기본은 settings.STATE_DIR/queue_state.json (git 추적 밖). 다른 폴더의 경로(테스트 등)는
그 옆 queue_state.json 을 쓴다 — 테스트가 라이브 상태 파일을 건드리지 않게 하려는 분리.

불변식:
- 파일이 없거나 깨졌으면 빈 상태로 폴백하지 않는다(항목 쪽은 StateError, 카드 쪽은 파일 없음만 빈 목록).
  깨진 파일은 StateError 로 멈추고 덮어쓰지 않는다.
- 쓰기는 flock 으로 직렬화하고 임시파일 → rename 으로 원자적으로 쓴다. 직전 파일은 .bak 로 남긴다.
- 한 섹션(items 또는 decisions)을 쓸 때 다른 섹션은 그대로 보존한다.
"""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
from typing import Callable

from . import settings

FORMAT_VERSION = 1
STATE_FILE = "queue_state.json"


class StateError(RuntimeError):
    """상태 파일 누락·파싱 실패 — 호출자는 실행을 멈춰야 한다(폴백 금지)."""


def state_path_for(backlog: Path) -> Path:
    """BACKLOG 경로 → 상태 파일 경로. 라이브 큐는 STATE_DIR, 그 밖은 BACKLOG 옆."""
    if Path(backlog) == settings.QUEUE_PATH:
        return settings.STATE_DIR / STATE_FILE
    return Path(backlog).parent / STATE_FILE


def decisions_path_for(anchor: Path) -> Path:
    """결정 카드 경로 인자(예: DECISIONS_PATH) → 실제 저장 파일. 같은 폴더의 queue_state.json 을 쓴다."""
    return Path(anchor).parent / STATE_FILE


def _read(path: Path) -> dict | None:
    """파일 원본. 없으면 None, 깨졌으면 StateError."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as e:
        raise StateError(f"상태 파일 읽기 실패: {path} ({e})") from e
    try:
        raw = json.loads(text)
    except ValueError as e:
        raise StateError(f"상태 파일 파싱 실패: {path} ({e})") from e
    if (not isinstance(raw, dict) or raw.get("version") != FORMAT_VERSION
            or not isinstance(raw.get("items"), dict) or not isinstance(raw.get("decisions", []), list)):
        raise StateError(f"상태 파일 형식 불일치: {path}")
    raw.setdefault("decisions", [])
    return raw


def load(path: Path) -> dict[str, dict]:
    """항목 id → 상태 dict. 파일이 없거나 형식이 틀리면 StateError."""
    raw = _read(path)
    if raw is None:
        raise StateError(f"상태 파일 없음: {path}")
    return raw["items"]


def load_decisions(path: Path) -> list[dict]:
    """결정 카드 목록. 파일이 아직 없으면 빈 목록(첫 실행), 깨졌으면 StateError."""
    raw = _read(path)
    return [] if raw is None else raw["decisions"]


def _mutate(path: Path, fn: Callable[[dict], None]) -> None:
    """잠근 채 읽고 fn 으로 고쳐 원자적으로 쓴다. 파일이 없으면 빈 구조에서 시작한다."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_name(path.name + ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        raw = _read(path) or {"version": FORMAT_VERSION, "items": {}, "decisions": []}
        fn(raw)
        body = json.dumps(raw, ensure_ascii=False, indent=1)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(body, encoding="utf-8")
        if path.exists():
            os.replace(path, path.with_name(path.name + ".bak"))
        os.replace(tmp, path)


def update(path: Path, item_id: str, fields: dict) -> None:
    """한 항목의 상태 필드를 병합 기록한다. 파일이 없으면 새로 만든다(최초 기록 시에만 허용)."""
    _mutate(path, lambda raw: raw["items"].setdefault(item_id, {}).update(fields))


def update_decisions(path: Path, fn: Callable[[list[dict]], list[dict]]) -> None:
    """결정 카드 목록을 fn 으로 바꿔 기록한다. 잠금 안에서 읽고 쓰므로 읽기-수정-쓰기가 원자적이다."""
    _mutate(path, lambda raw: raw.__setitem__("decisions", fn(raw["decisions"])))


# 상태로 취급하는 필드 — 이 값들은 external 모드에서 BACKLOG 메타가 아니라 상태 파일에 쓴다.
STATE_FIELDS = ("stage", "attempts", "fail_kind", "fail_reason", "asks", "answered", "resolution")

_EXTERNAL_MARK = "<!-- autopilot-state: external -->"


def declares_external(backlog: Path) -> bool:
    """BACKLOG 본문에 external 선언 줄이 있으면 True. 선언이 있으면 상태는 상태 파일이 권위다."""
    try:
        return any(line.strip() == _EXTERNAL_MARK for line in Path(backlog).read_text(encoding="utf-8").splitlines())
    except OSError:
        return False
