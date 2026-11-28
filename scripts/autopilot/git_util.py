"""오토파일럿용 git 조회 공용 함수 — 커밋 메시지에 항목 ID 가 있는지 판정한다.

reconcile(병합 승격)과 run_unit(배치 항목별 커밋 판정)이 같은 규칙을 쓰도록 한 곳에 둔다.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path


def find_commit(item_id: str, cwd: Path, rev_range: str = "HEAD") -> str:
    """rev_range 안에서 메시지에 item_id 가 들어간 가장 최근 커밋 해시. 없으면 빈 문자열.

    item_id 뒤에는 영숫자·하이픈이 아닌 문자나 줄 끝이 와야 한다 — AUD-aaa-1 이 AUD-aaa-10 에 잘못 맞지 않게.
    """
    r = subprocess.run(
        ["git", "log", rev_range, "-E", f"--grep={re.escape(item_id)}([^0-9A-Za-z-]|$)", "-1", "--format=%H"],
        cwd=cwd, capture_output=True, text=True,
    )
    return r.stdout.strip() if r.returncode == 0 else ""
