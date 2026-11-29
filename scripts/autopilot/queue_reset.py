"""큐 항목 재시작 — 실패·결정 대기·완료 항목을 queued 로 되돌리고 실행 이력 필드를 비운다.

사용: python -m scripts.autopilot.queue_reset <항목ID> [--path BACKLOG.md]
기본 경로는 settings.QUEUE_PATH. deps·scope·verify·mode 같은 정의 필드는 건드리지 않는다.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import queue, settings

RESET_FIELDS = {"stage": "queued", "attempts": 0, "fail_kind": "", "fail_reason": "",
                "asks": 0, "answered": [], "resolution": ""}


def reset(path: Path, item_id: str) -> str:
    """항목을 queued 로 되돌린다. 실패 사유를 반환(성공은 "")."""
    if next((it for it in queue.parse(path) if it.item_id == item_id), None) is None:
        return f"항목 없음: {item_id}"
    queue.update_item(path, item_id, **RESET_FIELDS)
    return ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="큐 항목을 queued 로 되돌린다")
    ap.add_argument("item_id")
    ap.add_argument("--path", type=Path, default=settings.QUEUE_PATH)
    args = ap.parse_args(argv)
    err = reset(args.path, args.item_id)
    if err:
        print(err, file=sys.stderr)
        return 1
    print(f"{args.item_id}: queued 로 되돌림")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
