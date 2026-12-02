"""앱 상태 요약 — 배포 적용기(콘솔)가 로컬 주소 `/ops/status` 로 읽는다(ADR-086).

담는 것: 폴더의 git 커밋(프로세스가 코드를 읽을 때 / 지금), 코드의 스키마 버전과 사용자 DB 들의 버전 범위,
동기화·재계산·AI 작업이 도는지. **사용자 식별 값(uid·이메일·폴더 이름)은 담지 않는다.** DB 는 읽기 전용으로 열고
(`mode=ro`) 짧게 기다린 뒤 못 열면 `unreadable` 로 센다. 앱 컨테이너에는 git 이 없어 `.git` 을 직접 읽는다.
"""
from __future__ import annotations

import re
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from src import db_coach
from src.db_setup import SCHEMA_VERSION
from src.utils.user_context import list_user_ids, project_root, users_root

PROCESS_STARTED = time.time()
RO_TIMEOUT_SEC = 0.5
_SHA = re.compile(r"[0-9a-f]{40}")
EMPTY_HEAD = {"commit": "", "branch": ""}


def _git_dirs(root: Path) -> tuple[Path, Path] | None:
    """(HEAD 가 있는 폴더, refs 가 있는 공통 폴더). worktree 의 `.git` 파일도 따라간다."""
    dot = root / ".git"
    if dot.is_dir():
        return dot, dot
    if dot.is_file():
        text = dot.read_text(encoding="utf-8", errors="replace")
        if text.startswith("gitdir:"):
            gitdir = Path(text.split(":", 1)[1].strip())
            common = gitdir / "commondir"
            return gitdir, (gitdir / common.read_text().strip()).resolve() if common.is_file() else gitdir
    return None


def _packed_ref(common: Path, ref: str) -> str:
    packed = common / "packed-refs"
    if not packed.is_file():
        return ""
    for line in packed.read_text(encoding="utf-8", errors="replace").splitlines():
        sha, _, name = line.partition(" ")
        if name == ref and _SHA.fullmatch(sha):
            return sha
    return ""


def read_head(root: Path | None = None) -> dict:
    """폴더의 현재 커밋과 브랜치. 읽지 못하면 빈 값(오류로 만들지 않는다)."""
    try:
        dirs = _git_dirs(root or project_root())
        if dirs is None:
            return dict(EMPTY_HEAD)
        gitdir, common = dirs
        head = (gitdir / "HEAD").read_text(encoding="utf-8", errors="replace").strip()
        if not head.startswith("ref:"):
            return {"commit": head if _SHA.fullmatch(head) else "", "branch": ""}
        ref = head.split(":", 1)[1].strip()
        loose = common / ref
        sha = loose.read_text(encoding="utf-8", errors="replace").strip() if loose.is_file() else _packed_ref(common, ref)
        return {"commit": sha if _SHA.fullmatch(sha) else "", "branch": ref.removeprefix("refs/heads/")}
    except (OSError, ValueError):
        return dict(EMPTY_HEAD)


def _query(path: Path, sql: str) -> tuple[str, int]:
    """읽기 전용 조회 1건 → ("ok"·"missing"·"error", 값). 파일이 없으면 missing, 표가 없으면 값 0."""
    if not path.is_file():
        return "missing", 0
    try:
        conn = sqlite3.connect(f"file:{quote(str(path))}?mode=ro", uri=True, timeout=RO_TIMEOUT_SEC)
        try:
            return "ok", int(conn.execute(sql).fetchone()[0])
        finally:
            conn.close()
    except sqlite3.OperationalError as e:
        return ("ok", 0) if "no such table" in str(e) else ("error", 0)
    except (sqlite3.DatabaseError, TypeError, ValueError):
        return "error", 0


def _threads(prefix: str) -> int:
    return sum(1 for t in threading.enumerate() if t.name.startswith(prefix) and t.is_alive())


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def collect(loaded: dict | None = None) -> dict:
    """상태 응답. loaded 는 프로세스가 시작 때 읽은 `read_head()`(없으면 지금 값으로 대신한다)."""
    head = read_head()
    versions: list[int] = []
    failed: set[Path] = set()  # 못 연 파일 — 조회가 아니라 파일 수로 센다
    busy = {"sync": 0, "recompute": 0, "ai_queued": 0, "ai_running": 0}
    users = list_user_ids(log_skipped=False)
    for uid in users:
        folder = users_root() / uid
        running, sync_jobs = folder / "running.db", folder / "sync_jobs.db"
        coach = db_coach.path_for(running)  # coach.db 이름 규칙은 db_coach 한 곳(ADR-085)
        queries = (
            (running, "PRAGMA user_version", None),
            (sync_jobs, "SELECT COUNT(*) FROM sync_jobs WHERE status IN ('pending','running') "
                        "AND service != 'recompute'", "sync"),
            (sync_jobs, "SELECT COUNT(*) FROM sync_jobs WHERE status IN ('pending','running') "
                        "AND service = 'recompute'", "recompute"),
            (coach, "SELECT COUNT(*) FROM ai_jobs WHERE state = 'queued'", "ai_queued"),
            (coach, "SELECT COUNT(*) FROM ai_jobs WHERE state = 'running'", "ai_running"),
        )
        for path, sql, key in queries:
            state, value = _query(path, sql)
            if state == "error":
                failed.add(path)
            elif state == "ok" and key:
                busy[key] += value
            elif state == "ok":
                versions.append(value)
    loaded = loaded or head
    return {"ok": True, "commit": loaded["commit"], "head": head["commit"], "branch": head["branch"],
            "schema_version": SCHEMA_VERSION,
            "db_versions": {"min": min(versions, default=None), "max": max(versions, default=None),
                            "users": len(users), "unreadable": len(failed)},
            "busy": busy, "threads": {"sync": _threads("bgsync-"), "recompute": _threads("recompute-")},
            "started_at": _iso(PROCESS_STARTED), "uptime_sec": int(time.time() - PROCESS_STARTED)}
