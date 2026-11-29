"""BACKLOG 큐 파싱 — 사람이 읽는 마크다운에 기계가 읽는 메타 주석을 병기한 항목을 다룬다.

형식(항목 줄 바로 다음 줄):
    - **[ID]** 설명
      <!-- autopilot: {"stage":"queued","mode":"auto","attempts":0,"deps":[]} -->

    (kind="code" 예시 — scope/verify로 파일 범위·완료 판정 커맨드를 명시. 메타 줄은
    반드시 한 줄이어야 한다 — _META_RE가 줄 단위로 매칭하므로 줄바꿈하면 파싱 실패)
    - **[ID]** 설명
      <!-- autopilot: {"stage":"queued","mode":"auto","attempts":0,"deps":[],"kind":"code","scope":["src/metrics/pmc.py","tests/test_pmc.py"],"verify":["python3 -m pytest tests/test_pmc.py -q"]} -->

- mode: "auto"인 항목만 자동 실행 대상 (메타 줄이 없으면 사람 전용 항목 — 파서가 건너뜀).
- stage: queued → in_progress → review → done. needs_decision 은 사람 결정 대기(DECISIONS.md), failed 는 검증·수정 실패(레거시 blocked 는 needs_decision 으로 읽는다)
  또는 _post_verify() 실패(run_unit.py) — 둘 다 사람이 확인해야 다음으로 못 넘어간다.
- deps: 이 ID들이 전부 stage=done이어야 실행 가능.
- kind: "docs"(기본) | "code". code는 run_unit.py가 다른 프롬프트·도구 허용·검증
  커맨드를 쓴다(settings.CODE_ALLOWED_TOOLS).
- critical: true 면 치명 결함 — next_runnable 이 먼저 집고 버전 작업(plan·idesign)·안정화 게이트보다 우선(ADR-068).
- fail_kind/fail_reason/asks/answered/resolution: 실패·결정 대기 사유와 처리 이력(값이 있을 때만 기록).
  fail_kind: asked(모델이 결정 요청)|verify|env|exec|sync|asked_loop. resolution: already_done|dropped|deferred.
- scope: code 전용. 이 unit이 건드려도 되는 경로 목록 — 프롬프트에 그대로 박아 범위를
  제한한다(강제 아님, 안내). 비어있으면 프롬프트가 "위험하니 채워서 등록" 경고를 낸다.
- verify: code 전용. 성공 판정에 쓸 셸 커맨드 목록 — claude -p가 성공을 보고해도
  run_unit.py가 워크트리에서 이 커맨드들을 독립적으로 다시 돌려 전부 0 종료해야
  stage=review로 넘어간다(하나라도 실패하면 failed). 비어있으면
  ".venv/bin/python -m pytest tests/ -q" 기본값을 쓴다.

정의(mode·deps·scope·verify 등)는 BACKLOG.md 메타에 두고, BACKLOG 헤더에
`<!-- autopilot-state: external -->` 선언이 있으면 런타임 상태(stage·attempts·fail_* 등)는
queue_state.json 이 권위다(S1·S2a). 선언이 없으면 상태도 메타 줄에 함께 둔다(이행 전 동작).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import queue_state, settings

_ITEM_RE = re.compile(r"^- \*\*\[([A-Za-z0-9_-]+)\]\*\* (.*)$")
_META_RE = re.compile(r"^(\s*)<!-- autopilot: (\{.*\}) -->\s*$")


_EXTRA_FIELDS = ("fail_kind", "fail_reason", "asks", "answered", "resolution")


@dataclass
class QueueItem:
    item_id: str
    text: str
    stage: str = "queued"
    mode: str = "manual"
    attempts: int = 0
    deps: list[str] = field(default_factory=list)
    kind: str = "docs"                              # "docs" | "code"
    scope: list[str] = field(default_factory=list)   # code 전용: 건드려도 되는 경로
    verify: list[str] = field(default_factory=list)  # code 전용: 성공 판정 커맨드
    critical: bool = False   # 치명 결함 — 다른 항목·버전 작업보다 먼저 처리
    fail_kind: str = ""      # failed/needs_decision 사유 분류: asked|verify|env|exec|sync|asked_loop
    fail_reason: str = ""    # 사유 한 줄(≤300자)
    asks: int = 0            # 모델이 결정을 요청한 횟수 (상한 초과 시 failed)
    answered: list[str] = field(default_factory=list)  # 답변 완료된 결정 id
    resolution: str = ""     # done 의 성격: already_done | dropped | deferred
    line_no: int = -1        # 항목 줄 번호 (0-indexed)
    meta_line_no: int = -1   # 메타 주석 줄 번호, 없으면 -1


def parse(path: Path, *, overlay: bool = True) -> list[QueueItem]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    items: list[QueueItem] = []
    i = 0
    while i < len(lines):
        m = _ITEM_RE.match(lines[i])
        if not m:
            i += 1
            continue
        item = QueueItem(item_id=m.group(1), text=m.group(2), line_no=i)
        # 설명이 여러 줄로 줄바꿈될 수 있으므로, 다음 항목/빈 줄 전까지 메타 주석을 찾는다
        # (i+1만 보면 줄바꿈된 설명 뒤에 붙은 메타를 조용히 놓친다 — 항목이 그냥 영원히
        # "manual"로 남아 무인 실행에서 빠지는 나쁜 실패 모드라 관대하게 스캔한다).
        j = i + 1
        while j < len(lines) and lines[j].strip() and not _ITEM_RE.match(lines[j]):
            meta_m = _META_RE.match(lines[j])
            if meta_m:
                try:
                    meta = json.loads(meta_m.group(2))
                except json.JSONDecodeError:
                    meta = {}
                item.stage = meta.get("stage", "queued")
                if item.stage == "blocked":  # 레거시: 사용자 결정 대기와 실패가 섞여 있었다 — 결정 대기로 읽는다
                    item.stage = "needs_decision"
                item.mode = meta.get("mode", "manual")
                item.attempts = int(meta.get("attempts", 0))
                item.deps = list(meta.get("deps", []))
                item.kind = meta.get("kind", "docs")
                item.scope = list(meta.get("scope", []))
                item.verify = list(meta.get("verify", []))
                item.critical = bool(meta.get("critical", False))
                item.fail_kind = str(meta.get("fail_kind", ""))
                item.fail_reason = str(meta.get("fail_reason", ""))
                item.asks = int(meta.get("asks", 0))
                item.answered = list(meta.get("answered", []))
                item.resolution = str(meta.get("resolution", ""))
                item.meta_line_no = j
                break
            j += 1
        items.append(item)
        i += 1
    if overlay and queue_state.declares_external(path):
        _overlay_state(path, items)
    return items


def _overlay_state(path: Path, items: list[QueueItem]) -> None:
    """external 모드: 상태 필드를 상태 파일 값으로 덮는다. 상태 레코드가 없는 항목은 메타 값을 시드로 쓴다."""
    recs = queue_state.load(queue_state.state_path_for(path))
    for it in items:
        rec = recs.get(it.item_id)
        if not rec:
            continue
        for k in queue_state.STATE_FIELDS:
            if k in rec:
                setattr(it, k, rec[k])


def find_malformed_meta(path: Path) -> list[str]:
    """`<!-- autopilot:` 로 시작하지만 그 줄에서 _META_RE로 안 닫히는 줄을 찾는다.

    흔한 실수: JSON을 가독성 좋으라고 여러 줄로 줄바꿈 — 파서는 그 항목을 그냥
    mode="manual"로 조용히 취급해버려서(파싱 에러도, 예외도 없음) 무인 실행에서
    영원히 빠지는데 아무 경고도 안 뜬다. status.py가 이 함수로 사전에 잡아낸다.
    """
    if not path.exists():
        return []
    warnings = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if "<!-- autopilot:" in line and not _META_RE.match(line):
            warnings.append(f"{i + 1}행: 메타 주석이 한 줄로 안 닫힘(줄바꿈 의심) — {line.strip()[:80]}")
    return warnings


def find_missing_meta(path: Path) -> list[str]:
    """메타 주석이 없는 항목(= 조용히 manual·queued 취급되어 무인 실행에서 빠지는 항목)을 찾는다.

    완료된 옛 항목도 포함된다 — 의도적 수동 항목이면 `mode:"manual"` 메타를 붙여 경고를 끈다.
    """
    return [f"{it.line_no + 1}행 [{it.item_id}]" for it in parse(path) if it.meta_line_no < 0]


def add_meta(path: Path, item_id: str, **fields) -> None:
    """메타 주석이 없는 항목에 메타 줄을 새로 삽입(항목 본문 마지막 줄 바로 뒤)."""
    target = next((it for it in parse(path) if it.item_id == item_id), None)
    if target is None:
        raise ValueError(f"항목 없음: {item_id}")
    if target.meta_line_no >= 0:
        raise ValueError(f"이미 메타 있음: {item_id}")
    lines = path.read_text(encoding="utf-8").splitlines()
    end = target.line_no + 1
    while end < len(lines) and lines[end].strip() and not _ITEM_RE.match(lines[end]):
        end += 1
    lines.insert(end, "  <!-- autopilot: {} -->")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    update_item(path, item_id, **{"stage": "queued", "mode": "manual", **fields})


def next_runnable(items: list[QueueItem]) -> QueueItem | None:
    """실행 가능한 첫 항목 — 치명(critical) 항목이 있으면 파일 순서보다 먼저."""
    done = {it.item_id for it in items if it.stage == "done"}
    ready = [it for it in items if it.mode == "auto" and it.stage == "queued" and all(d in done for d in it.deps)]
    return next((it for it in ready if it.critical), ready[0] if ready else None)


def next_batch(items: list[QueueItem], max_size: int | None = None) -> list[QueueItem]:
    """scope 가 겹치는 실행 가능 항목들을 한 번의 claude -p 호출로 묶을 배치를 고른다.

    불변식: next_batch(items)[0] == next_runnable(items) (배치 크기 1 이면 오늘과 동일 경로).
    critical 은 항상 단독, scope 가 비어 있는 항목은 절대 묶이지 않고, kind 가 다르면 묶지 않는다.
    """
    max_size = max_size if max_size is not None else settings.BATCH_MAX_UNITS
    done = {it.item_id for it in items if it.stage == "done"}
    ready = [it for it in items if it.mode == "auto" and it.stage == "queued" and all(d in done for d in it.deps)]
    if not ready:
        return []
    critical = [it for it in ready if it.critical]
    if critical:
        return [critical[0]]
    anchor = ready[0]
    if not anchor.scope or max_size <= 1:
        return [anchor]
    batch, union = [anchor], set(anchor.scope)
    for it in ready[1:]:
        if len(batch) >= max_size:
            break
        if it.critical or it.kind != anchor.kind or not it.scope:
            continue
        if union & set(it.scope):
            batch.append(it)
            union |= set(it.scope)
    return batch


def _block_end(lines: list[str], start: int) -> int:
    end = start + 1
    while end < len(lines) and lines[end].strip() and not _ITEM_RE.match(lines[end]):
        end += 1
    return end


def move_item(path: Path, item_id: str, where: str) -> str:
    """대기(queued·auto) 항목 블록(항목 줄~메타 줄)을 파일에서 위로 옮긴다 — where: up(바로 앞 대기 항목 앞) | top(맨 앞 대기 항목 앞). 실패 사유를 반환(성공은 "")."""
    items = parse(path)
    me = next((it for it in items if it.item_id == item_id), None)
    if me is None or me.stage != "queued" or me.mode != "auto":
        return "대기 항목이 아님"
    before = [it for it in items if it.stage == "queued" and it.mode == "auto" and it.line_no < me.line_no]
    if where not in ("up", "top"):
        return "없는 동작"
    if not before:
        return "이미 맨 앞"
    dest = before[-1] if where == "up" else before[0]
    lines = path.read_text(encoding="utf-8").splitlines()
    block = lines[me.line_no:_block_end(lines, me.line_no)]
    del lines[me.line_no:me.line_no + len(block)]
    lines[dest.line_no:dest.line_no] = block
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ""


def update_item(path: Path, item_id: str, **fields) -> None:
    """항목의 메타 주석 한 줄만 갱신. 문서의 나머지 내용은 손대지 않는다."""
    items = parse(path, overlay=False)  # 메타 줄 위치만 필요 — 상태 파일이 아직 없어도 첫 기록을 허용
    target = next((it for it in items if it.item_id == item_id), None)
    if target is None or target.meta_line_no < 0:
        raise ValueError(f"메타 주석 없는 항목은 갱신 불가: {item_id}")

    target.stage = fields.get("stage", target.stage)
    target.mode = fields.get("mode", target.mode)
    target.attempts = fields.get("attempts", target.attempts)
    target.deps = fields.get("deps", target.deps)
    target.kind = fields.get("kind", target.kind)
    target.scope = fields.get("scope", target.scope)
    target.verify = fields.get("verify", target.verify)
    target.critical = fields.get("critical", target.critical)
    for k in _EXTRA_FIELDS:
        setattr(target, k, fields.get(k, getattr(target, k)))

    external = queue_state.declares_external(path)
    if external:
        st = {k: fields[k] for k in queue_state.STATE_FIELDS if k in fields}
        if st:
            queue_state.update(queue_state.state_path_for(path), item_id, st)
    lines = path.read_text(encoding="utf-8").splitlines()
    indent_m = _META_RE.match(lines[target.meta_line_no])
    indent = indent_m.group(1) if indent_m else "  "
    # kind/scope/verify는 값이 있을 때만 적는다 — docs(기본값) 항목의 메타 줄 모양을
    # 지금까지와 동일하게 유지해 기존 항목 diff를 안 만든다.
    meta = {"mode": target.mode, "deps": target.deps}
    if not external:  # external 모드에서는 상태(stage·attempts)를 메타에 쓰지 않는다
        meta.update({"stage": target.stage, "attempts": target.attempts})
    if target.kind != "docs":
        meta["kind"] = target.kind
    if target.scope:
        meta["scope"] = target.scope
    if target.verify:
        meta["verify"] = target.verify
    if target.critical:
        meta["critical"] = True
    for k in (() if external else _EXTRA_FIELDS):
        if getattr(target, k):
            meta[k] = getattr(target, k)
    lines[target.meta_line_no] = f"{indent}<!-- autopilot: {json.dumps(meta, ensure_ascii=False)} -->"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
