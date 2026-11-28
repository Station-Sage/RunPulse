"""배치 실행 — scope 가 겹치는 여러 항목을 claude -p 한 번으로 처리하고 항목별로 결과를 판정한다.

run_unit.run_once 가 배치 크기 2 이상일 때만 호출한다(크기 1 은 기존 단일 경로 그대로).
항목별 판정 기준(서로 독립):
  - DECISIONS.md 에 `## [항목ID]` 섹션이 이번 실행에 추가됨 → 결정 요청(needs_decision)
  - 커밋 제목에 항목 ID 가 있음(pre_head..HEAD) → 도달한 것으로 보고 verify 독립 재실행
  - 둘 다 없음 → 세션이 거기까지 못 감: queued 로 되돌리고 시도 횟수는 그대로
"""
from __future__ import annotations

import time

from scripts.audit import progress
from . import fail_handling, git_util, ledger, leftovers, notify, queue, run_unit, settings, size_followup, stream, trailers
from .prompts import build_batch_prompt, build_cmd

_SUCCESS = "success"


def execute(batch: list[queue.QueueItem], pre_head: str) -> int:
    """배치 1건 실행 → 항목별 stage 전이 → 알림. 항상 0 을 돌려준다(정상 처리)."""
    ids = ",".join(it.item_id for it in batch)
    progress.mark(f"[배치] {len(batch)}건을 claude 1회로 실행 — {ids}")
    cmd = build_cmd(build_batch_prompt(batch), "code", len(batch))
    outcome = _run_claude_batch(cmd, settings.RUN_TIMEOUT_SEC_CODE * len(batch), ids)
    if pre_head:
        trailers.scrub_range(settings.WORKTREE_DIR, pre_head)
    ledger.append({"unit_id": ids, **outcome})

    judged = _judge(batch, pre_head, outcome)
    review_ids = [it.item_id for it, stage, _, _ in judged if stage == "review" and it.kind == "code"]
    # 미커밋 잔여물의 귀속은 "검토 항목 1개 + 배치의 나머지가 모두 도달" 일 때만 확실하다.
    # 도달하지 못한 항목이 같은 scope 파일을 부분 수정했을 수 있으므로 그때는 자동 커밋을 보류한다.
    reached_all = all(stage != "queued" for _, stage, _, _ in judged)
    notes: list[str] = []
    for it, stage, extra, note in judged:
        if stage == "review" and it.kind == "code":
            if len(review_ids) == 1 and reached_all:
                note = leftovers.commit_leftovers(it, settings.WORKTREE_DIR)
            else:
                note = "미커밋 변경 가능성 있음 — 배치 내 다른 항목이 미도달·검토 중이라 자동 커밋 보류, 사람 확인 필요"
            added = size_followup.append_followups(it, settings.WORKTREE_DIR, settings.QUEUE_PATH)
            if added:
                note += f" 300줄 초과 — 분리/보류 결정 대기: {', '.join(added)}"
        queue.update_item(settings.QUEUE_PATH, it.item_id, stage=stage, **extra)
        if note:
            notes.append(f"{it.item_id}: {note[:200]}")

    summary = ", ".join(f"{it.item_id}→{stage}" for it, stage, _, _ in judged)
    cost = outcome.get("cost_usd")
    cost_str = f"${cost:.3f}" if cost is not None else "N/A"
    notify.send(f"[autopilot] 배치 {len(batch)}건 → {outcome['outcome']} ({summary}, cost={cost_str}, "
                f"{outcome['duration_s']:.0f}s)" + (f"\n노트: {' / '.join(notes)[:500]}" if notes else ""))
    print(f"[done-batch] {summary} cost={cost_str}")
    return 0


def _judge(batch: list[queue.QueueItem], pre_head: str, outcome: dict) -> list[tuple]:
    """항목별 (item, stage, 추가필드, 노트) 목록. 도달하지 못한 항목은 stage=queued·attempts 불변 —
    단, 뒤 순번이 밀린 사유를 알 수 있게 fail_kind="batch_blocked"로 가로막은 항목을 남긴다
    (그냥 queued 로만 두면 관제 화면에서 '그냥 대기 중'과 구분이 안 돼 사람이 놓치기 쉽다)."""
    sections = fail_handling.parse_sections(fail_handling.added_text(settings.WORKTREE_DIR, pre_head))
    result, hit = [], []
    blocker = ""
    for it in batch:
        sec = next((s for s in sections if s["id"] == it.item_id), None)
        committed = bool(pre_head) and bool(git_util.find_commit(it.item_id, settings.WORKTREE_DIR, f"{pre_head}..HEAD"))
        if sec is None and not committed:
            extra = {"attempts": it.attempts}
            if blocker:
                extra.update(fail_kind="batch_blocked", fail_reason=f"배치 동반 항목 {blocker}가 결정/검증에서 멈춰 착수하지 못함")
            result.append((it, "queued", extra, ""))
            hit.append(False)
            continue
        if sec is not None:
            stage, extra, note = run_unit._asked_transition(it, sec)
        elif it.kind != "code":
            stage, extra, note = "review", {}, ""
        else:
            verified, note = run_unit._timed_verify(it)
            stage, extra = ("review", {}) if verified else run_unit._handle_verify_failure(it, note)
        if stage != "review":
            blocker = it.item_id
        result.append((it, stage, extra, note))
        hit.append(True)
    if not any(hit):  # 성공이라 보고해도 항목을 하나도 못 끝냈으면 실패로 센다 — 안 세면 같은 배치를 무한 재시도
        return _no_progress(batch, outcome)
    return result


def _no_progress(batch: list[queue.QueueItem], outcome: dict) -> list[tuple]:
    """아무 항목도 도달하지 못했고 실행 자체가 실패 — 단일 경로의 실행 실패 규칙을 맨 앞 항목에 적용."""
    if settings.STOP_PATH.exists():  # 콘솔 즉시중지 — 실패가 아니므로 시도 횟수를 되돌린다
        return [(it, "queued", {"attempts": it.attempts}, "") for it in batch]
    first, *rest = batch
    out = [(it, "queued", {"attempts": it.attempts}, "") for it in rest]
    if first.attempts + 1 >= 2:
        reason = f"배치 실행({outcome['outcome']})에서 항목을 완료하지 못함 2회 연속"
        run_unit._register_failed_card(first, "exec", reason)
        out.insert(0, (first, "failed", {"fail_kind": "exec", "fail_reason": reason}, reason))
    else:
        out.insert(0, (first, "queued", {}, ""))  # attempts 는 in_progress 표시 때 이미 +1
    return out


def _run_claude_batch(cmd: list[str], timeout: float, label: str) -> dict:
    """배치 claude 1회 실행 — run_unit._run_claude 와 같은 결과 형식(로그 파일명만 항목 ID 목록)."""
    started = time.time()
    stdout, returncode, timed_out = stream.run(cmd, timeout, settings.WORKTREE_DIR, unit_id=label)
    duration = time.time() - started
    parsed = run_unit._parse_stream(stdout)
    settings.RUN_LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = settings.RUN_LOG_DIR / f"{int(started)}_{label.replace(',', '+')}.jsonl"
    log_path.write_text(stdout, encoding="utf-8")
    result = parsed["result"] or {}
    if timed_out:
        outcome = "timeout"
    elif result.get("subtype") == _SUCCESS and not result.get("is_error"):
        outcome = _SUCCESS
    else:
        outcome = "error"
    return {
        "outcome": outcome, "cost_usd": result.get("total_cost_usd"), "num_turns": result.get("num_turns"),
        "duration_s": round(duration, 1), "rate_limit": parsed["rate_limit_info"], "returncode": returncode,
        "log_path": str(log_path), "result_subtype": result.get("subtype"),
    }
