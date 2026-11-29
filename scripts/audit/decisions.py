"""구조화 결정함(A2) — 사용자 결정 대기 건을 queue_state.json 의 decisions 키에 기록한다(S2a, 옛 pending_decisions.json 대체). 관제 콘솔 결정함이 그대로 읽는다.

레코드: {id, kind, status(open|chosen|redo|applied), finding, scope, verify, rounds, summary, why, options[{key,name,pros,cons}], recommendation, revert, created, choice}.
마크다운 보고서(pending_decisions.md)는 사람이 파일로 읽을 때를 위해 유지한다.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from scripts.autopilot import queue_state, settings

# cwd 상대경로가 아니라 settings.STATE_DIR(오토파일럿 호스트 고정 경로) 기준 — 실행 위치에
# 따라 다른 파일을 보는 사고를 막는다(settings.py 참고).
DECISIONS_PATH = settings.STATE_DIR / "pending_decisions.json"  # 경로 기준점 — 실제 저장은 같은 폴더의 queue_state.json(decisions 키)
REVERT = "git revert <커밋>; 관련 BACKLOG 항목 stage 를 needs_decision 으로 되돌림"


DEFAULT_OPTIONS = [
    {"name": "제안된 수정 진행", "pros": "발견된 문제가 해소된다", "cons": "설계안 없이 발견 내용의 fix 문구대로 진행하므로 범위가 넓을 수 있다"},
    {"name": "보류·무시", "pros": "변경 없음, 위험 없음", "cons": "문제가 그대로 남고 다음 감사에서 다시 보고될 수 있다"},
]


def build(iid: str, finding: dict, d: dict) -> dict:
    """결정 레코드. 설계안이 비어 있으면(등급 분류 미사용 등) 발견 내용으로 요약·기본 2안을 채운다."""
    dz = d.get("design", {}) or {}
    raw = dz.get("options") or DEFAULT_OPTIONS
    opts = [{"key": chr(65 + i), "name": str(o.get("name", "")), "pros": str(o.get("pros", "")), "cons": str(o.get("cons", ""))}
            for i, o in enumerate(raw)]
    fnd = {k: finding.get(k, "") for k in ("kind", "impact", "fix", "perspective")}
    fnd["cells"] = [str(c) for c in finding.get("cells", [])][:20]
    return {"id": iid, "kind": finding["kind"], "status": "open",
            "summary": dz.get("summary") or f"{finding['kind']}: {finding.get('impact', '')}".strip(": "),
            "why": d.get("why", ""), "options": opts, "recommendation": dz.get("recommendation", ""), "revert": REVERT,
            "finding": fnd, "scope": list(dz.get("scope", [])), "verify": list(dz.get("verify", [])), "rounds": 1,
            "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "choice": None}


def _store(path: Path | None) -> Path:
    """카드 저장 파일 = 경로 옆 queue_state.json 의 decisions 키(S2a: pending_decisions.json 은 더 이상 쓰지 않는다)."""
    return queue_state.decisions_path_for(path or DECISIONS_PATH)


def load(path: Path | None = None) -> list[dict]:
    """깨진 상태 파일은 StateError 로 멈춘다(빈 목록 폴백 금지 — 기존 카드가 사라지는 사고를 막는다)."""
    return queue_state.load_decisions(_store(path))


def append(recs: list[dict], path: Path | None = None, fresh: bool = False) -> None:
    """id 로 중복을 건너뛴다. fresh=True 면 같은 id 의 닫힌(applied) 카드를 대체해 새 open 카드를 등록한다(재실패 대응)."""
    def fn(cur: list[dict]) -> list[dict]:
        if fresh:
            new_ids = {r["id"] for r in recs}
            cur = [r for r in cur if not (r["id"] in new_ids and r.get("status") == "applied")]
        have = {r["id"] for r in cur}
        return cur + [r for r in recs if r["id"] not in have]
    queue_state.update_decisions(_store(path), fn)


def save(data: list[dict], path: Path | None = None) -> None:
    queue_state.update_decisions(_store(path), lambda _cur: list(data))


CLOSED_KEEP = 20


def prune(data: list[dict], keep: int = CLOSED_KEEP) -> list[dict]:
    """닫힌(applied) 결정은 최신 keep 건만 남긴다. open/chosen/redo 는 절대 지우지 않는다."""
    closed = sorted((r for r in data if r["status"] == "applied"), key=lambda r: str(r.get("created", "")), reverse=True)
    drop = {id(r) for r in closed[keep:]}
    return [r for r in data if id(r) not in drop]


def choose(iid: str, choice: str, path: Path | None = None, text: str = "") -> dict | None:
    """choice = 옵션 key(A,B…) → status chosen, 'redo' → status redo(다른 제안 요청). text = 사용자 의견(선택). 대상 레코드를 돌려준다."""
    out: dict = {}

    def fn(data: list[dict]) -> list[dict]:
        rec = next((r for r in data if r["id"] == iid), None)
        if rec is None:
            return data
        rec["status"] = "redo" if choice == "redo" else "chosen"
        rec["choice"] = choice
        if text.strip():
            rec["text"] = text.strip()[:1000]
        out["rec"] = dict(rec)
        return data
    queue_state.update_decisions(_store(path), fn)
    return out.get("rec")


def save_note(iid: str, text: str, path: Path | None = None) -> dict | None:
    """선택·상태 변경 없이 사용자 의견만 저장한다(빈 문자열이면 지움). 대상 레코드를 돌려준다."""
    out: dict = {}

    def fn(data: list[dict]) -> list[dict]:
        rec = next((r for r in data if r["id"] == iid), None)
        if rec is not None:
            rec["text"] = text.strip()[:1000]
            out["rec"] = dict(rec)
        return data
    queue_state.update_decisions(_store(path), fn)
    return out.get("rec")
