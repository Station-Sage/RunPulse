"""큐 런타임 상태 저장소 — BACKLOG.md 의 정의(mode·deps·scope·verify 등)와 분리된 상태(stage·attempts·fail_*·결정 카드)를 담는다.

위치: 기본은 settings.STATE_DIR/queue_state.json (git 추적 밖). BACKLOG 가 아닌 임의 경로(테스트 등)는
그 BACKLOG 옆 queue_state.json 을 쓴다 — 테스트가 라이브 상태 파일을 건드리지 않게 하려는 분리.

불변식:
- 파일이 없거나 깨졌으면 빈 상태로 폴백하지 않고 StateError 를 낸다. 빈 상태 폴백은 done 항목을
  전부 queued 로 되돌려 재실행시키므로 금지.
- 쓰기는 flock 으로 직렬화하고 임시파일 → rename 으로 원자적으로 쓴다. 직전 파일은 .bak 로 남긴다.
"""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path

from . import settings

FORMAT_VERSION = 1


class StateError(RuntimeError):
    """상태 파일 누락·파싱 실패 — 호출자는 실행을 멈춰야 한다(폴백 금지)."""


def state_path_for(backlog: Path) -> Path:
    """BACKLOG 경로 → 상태 파일 경로. 라이브 큐는 STATE_DIR, 그 밖은 BACKLOG 옆."""
    if Path(backlog) == settings.QUEUE_PATH:
        return settings.STATE_DIR / "queue_state.json"
    return Path(backlog).parent / "queue_state.json"


def load(path: Path) -> dict[str, dict]:
    """항목 id → 상태 dict. 파일이 없거나 형식이 틀리면 StateError."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise StateError(f"상태 파일 없음: {path}") from e
    except (OSError, ValueError) as e:
        raise StateError(f"상태 파일 읽기/파싱 실패: {path} ({e})") from e
    if not isinstance(raw, dict) or raw.get("version") != FORMAT_VERSION or not isinstance(raw.get("items"), dict):
        raise StateError(f"상태 파일 형식 불일치: {path}")
    return raw["items"]


def _lock_path(path: Path) -> Path:
    return path.with_name(path.name + ".lock")


def update(path: Path, item_id: str, fields: dict) -> None:
    """한 항목의 상태 필드를 병합 기록한다. 파일이 없으면 새로 만든다(최초 기록 시에만 허용)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(_lock_path(path), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            items = load(path)
        except StateError:
            if path.exists():
                raise  # 깨진 파일을 덮어쓰지 않는다
            items = {}
        items.setdefault(item_id, {}).update(fields)
        body = json.dumps({"version": FORMAT_VERSION, "items": items}, ensure_ascii=False, indent=1)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(body, encoding="utf-8")
        if path.exists():
            os.replace(path, path.with_name(path.name + ".bak"))
        os.replace(tmp, path)


# 상태로 취급하는 필드 — 이 값들은 external 모드에서 BACKLOG 메타가 아니라 상태 파일에 쓴다.
STATE_FIELDS = ("stage", "attempts", "fail_kind", "fail_reason", "asks", "answered", "resolution")

_EXTERNAL_MARK = "<!-- autopilot-state: external -->"


def declares_external(backlog: Path) -> bool:
    """BACKLOG 본문에 external 선언 줄이 있으면 True. 선언이 있으면 상태는 상태 파일이 권위다."""
    try:
        return any(line.strip() == _EXTERNAL_MARK for line in Path(backlog).read_text(encoding="utf-8").splitlines())
    except OSError:
        return False
