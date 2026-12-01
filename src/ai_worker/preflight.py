"""코치 엔진 시작 점검 — CLI 판·토큰·DB 권한·coach.db 준비 상태·작업 폴더."""
from __future__ import annotations

import os
import re
import sqlite3
import subprocess
from pathlib import Path

from src import db_coach
from src.ai_worker import cli_runner as cr

ALLOWED_CLI_MAJORS = {2}
_VER = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def check_cli(claude_bin: str) -> tuple[str | None, str]:
    """(문제 사유 또는 None, CLI 판)."""
    try:
        out = subprocess.run([claude_bin, "--version"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"cli_missing:{e}", ""
    m = _VER.search(out)
    if not m or int(m.group(1)) not in ALLOWED_CLI_MAJORS:
        return f"cli_version_unsupported:{out.strip()}", ""
    return None, m.group(0)


def check_databases(running_path: str) -> str | None:
    """running.db 는 읽기, 옆의 coach.db 는 쓰기가 돼야 한다(ADR-085). 엔진은 coach.db 를 만들지 않는다."""
    if not os.access(running_path, os.R_OK):
        return f"db_not_readable:{running_path}"
    coach = str(db_coach.path_for(running_path))
    for suffix in ("", "-wal", "-shm"):
        p = coach + suffix
        if os.path.exists(p) and not os.access(p, os.W_OK):
            return f"db_not_writable:{p}"
    try:
        state = db_coach.state_of(coach)
    except sqlite3.Error as e:
        return f"coach_db_unreadable:{e}"
    return None if state >= db_coach.LIVE else f"coach_db_not_ready:{coach}"


def check(claude_bin: str, running_path: str, work_dir: Path) -> tuple[str | None, str]:
    """(문제 사유 또는 None, CLI 판) — 앞선 문제가 있으면 뒤는 보지 않는다."""
    bad, version = check_cli(claude_bin)
    if bad:
        return bad, version
    token_file = os.environ.get(cr.TOKEN_FILE_ENV)
    if token_file and not cr.read_token(token_file):
        return f"token_unavailable:{token_file}", version
    bad = check_databases(running_path)
    if bad:
        return bad, version
    work_dir.mkdir(parents=True, exist_ok=True)
    if any(work_dir.iterdir()):
        return f"work_dir_not_empty:{work_dir}", version
    return None, version
