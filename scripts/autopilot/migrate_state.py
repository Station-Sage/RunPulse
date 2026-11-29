"""S3 이행 — BACKLOG 메타의 상태 필드와 pending_decisions.json 을 queue_state.json 으로 옮긴다.

기본은 dry-run(파일을 쓰지 않고 계획만 출력). --apply 를 줘야 쓴다. 멱등: 상태 파일에 이미 있는
항목·카드 id 는 건너뛴다. BACKLOG 파일은 수정하지 않는다(메타 정리는 S4).

사용: python -m scripts.autopilot.migrate_state [--backlog P] [--pending P] [--apply]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import queue, queue_state, settings


def _pending_cards(pending: Path) -> list[dict]:
    if not pending.exists():
        return []
    try:
        data = json.loads(pending.read_text(encoding="utf-8"))
    except ValueError as e:
        raise queue_state.StateError(f"pending 파일 파싱 실패: {pending} ({e})") from e
    if not isinstance(data, list):
        raise queue_state.StateError(f"pending 파일 형식 불일치: {pending}")
    return data


def plan(backlog: Path, pending: Path) -> dict:
    """옮길 항목·카드를 계산한다(파일 변경 없음). 반환: {state, items: {id: 필드}, cards: [카드]}."""
    state = queue_state.state_path_for(backlog)
    have_items = queue_state.load(state) if state.exists() else {}
    have_cards = {r["id"] for r in queue_state.load_decisions(state)} if state.exists() else set()
    items = {}
    for it in queue.parse(backlog, overlay=False):
        if it.meta_line_no < 0 or it.item_id in have_items:
            continue
        items[it.item_id] = {k: getattr(it, k) for k in queue_state.STATE_FIELDS}
    cards = [r for r in _pending_cards(pending) if r.get("id") not in have_cards]
    return {"state": state, "items": items, "cards": cards}


def apply(p: dict) -> None:
    """계획을 상태 파일에 기록한다. 항목은 하나씩 병합, 카드는 한 번에 덧붙인다."""
    for iid, fields in p["items"].items():
        queue_state.update(p["state"], iid, fields)
    if p["cards"]:
        queue_state.update_decisions(p["state"], lambda cur: cur + p["cards"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="BACKLOG 상태·pending_decisions.json → queue_state.json (기본 dry-run)")
    ap.add_argument("--backlog", type=Path, default=settings.QUEUE_PATH)
    ap.add_argument("--pending", type=Path, default=settings.STATE_DIR / "pending_decisions.json")
    ap.add_argument("--apply", action="store_true", help="실제로 쓴다(없으면 dry-run)")
    args = ap.parse_args(argv)
    p = plan(args.backlog, args.pending)
    mode = "적용" if args.apply else "dry-run"
    print(f"[{mode}] 상태 파일: {p['state']}")
    print(f"  옮길 항목: {len(p['items'])}건 " + ", ".join(sorted(p["items"])[:20]))
    print(f"  옮길 결정 카드: {len(p['cards'])}건")
    if args.apply:
        apply(p)
        print("  기록 완료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
