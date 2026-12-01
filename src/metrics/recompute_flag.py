"""전체 지표 재계산이 도는 중인지의 표시(앱 프로세스 메모리) — "재계산 중에 만든 답" 판정용(ADR-085).

동기화 뒤 재계산과 수동 재계산이 `running()` 으로 감싼다. 서버에서 명령으로 돌린 재계산은 보이지 않는다.
앱은 워커 1개라 프로세스 메모리로 충분하다(재시작하면 재계산도 함께 끝난다).
"""
from __future__ import annotations

import threading
from contextlib import contextmanager

_lock = threading.Lock()
_active: dict[str, int] = {}
_started: dict[str, int] = {}


@contextmanager
def running(user_id: str | None):
    key = user_id or "default"
    with _lock:
        _active[key] = _active.get(key, 0) + 1
        _started[key] = _started.get(key, 0) + 1
    try:
        yield
    finally:
        with _lock:
            _active[key] -= 1


def mark(user_id: str | None) -> tuple[bool, int]:
    """지금의 (도는 중인가, 지금까지 시작한 횟수) — overlapped 에 넘긴다."""
    key = user_id or "default"
    with _lock:
        return _active.get(key, 0) > 0, _started.get(key, 0)


def overlapped(user_id: str | None, since: tuple[bool, int]) -> bool:
    """since 를 얻은 때부터 지금까지 재계산이 한 번이라도 겹쳤는가."""
    active, count = mark(user_id)
    return since[0] or active or count != since[1]
