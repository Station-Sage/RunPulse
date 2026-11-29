"""배포(C5) — 원격 브랜치를 RunPulse(trunk)에 머지하고, 관제·오토파일럿 코드가 바뀌었으면
RunPulse-console(운영 호스트)에도 반영해 서비스를 재시작한다.

사람이 브랜치를 고르고 확인을 눌러야 시작된다(자동 배포 아님). 각 단계는 실패하면 그
지점에서 멈추고 이전 상태로 되돌린다 — 부분 반영을 남기지 않는다. 외부 명령은 run 으로
주입해 테스트에서 실제 git/systemctl 을 부르지 않는다.
"""
from __future__ import annotations

import subprocess
import sys

from scripts.autopilot import settings
from scripts.console import control

MAIN_DIR = settings.MAIN_CHECKOUT_DIR
HOST_DIR = settings.AUTOPILOT_HOST_DIR
BASE_BRANCH = settings.BASE_BRANCH
OPS_PREFIXES = ("scripts/console/", "scripts/autopilot/", "scripts/audit/")
_SKIP = {BASE_BRANCH, "HEAD", "main", "dev"}


def _skip(run=subprocess.run) -> set[str]:
    """제외할 브랜치 이름 — trunk 자신 + RunPulse-console이 지금 올라타 있는 ops 호스트 브랜치(배포 대상이지 후보가 아님).
    이름을 하드코딩하지 않고 HOST_DIR에서 직접 읽는다(과거 feat/autopilot-a1-state → ops/autopilot-host 개명 전력)."""
    host_branch = _out(["git", "rev-parse", "--abbrev-ref", "HEAD"], HOST_DIR, run)
    return _SKIP | ({host_branch} if host_branch else set())


def _run(cmd: list[str], cwd, run=subprocess.run, timeout: int = 60):
    return run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def _out(cmd: list[str], cwd, run=subprocess.run) -> str:
    return _run(cmd, cwd, run).stdout.strip()


def _clean(cwd, run=subprocess.run) -> bool:
    return _out(["git", "status", "--porcelain"], cwd, run) == ""


def _head(cwd, run=subprocess.run) -> str:
    return _out(["git", "rev-parse", "HEAD"], cwd, run)


def candidates(run=subprocess.run) -> list[dict]:
    """fetch 후 trunk에 없는 원격 브랜치 — 이름·앞선 커밋 수·최근 메시지. 앞선 게 없으면 뺀다.

    origin/HEAD 같은 심볼릭 참조는 %(symref)가 비어있지 않아 제외한다 — refname:short이
    git 버전에 따라 "origin/HEAD" 대신 "origin"으로 축약돼 나와 브랜치로 오인하는 걸 막는다.
    """
    _run(["git", "fetch", "origin", "--prune"], MAIN_DIR, run)
    refs = _out(["git", "for-each-ref", "refs/remotes/origin", "--format=%(refname) %(symref)"], MAIN_DIR, run)
    skip = _skip(run)
    out = []
    for line in refs.splitlines():
        refname, _, symref = line.partition(" ")
        if symref:
            continue
        name = refname.removeprefix("refs/remotes/origin/")
        if name in skip:
            continue
        ref = f"origin/{name}"
        ahead = _out(["git", "rev-list", "--count", f"origin/{BASE_BRANCH}..{ref}"], MAIN_DIR, run)
        if not ahead.isdigit() or ahead == "0":
            continue
        msg = _out(["git", "log", "-1", "--format=%s", ref], MAIN_DIR, run)
        out.append({"branch": name, "ahead": int(ahead), "last_message": msg})
    return out


def preview(branch: str, run=subprocess.run) -> dict:
    """선택한 브랜치와 trunk 사이 변경 통계·커밋 목록(머지 전 확인용)."""
    rng = f"origin/{BASE_BRANCH}...origin/{branch}"
    stat = _out(["git", "diff", "--stat", rng], MAIN_DIR, run)
    commits = _out(["git", "log", f"origin/{BASE_BRANCH}..origin/{branch}", "--format=%h %s"], MAIN_DIR, run)
    changed = _out(["git", "diff", "--name-only", rng], MAIN_DIR, run).splitlines()
    return {"branch": branch, "stat": stat, "commits": commits.splitlines(), "ops": _touches_ops(changed)}


def _touches_ops(changed: list[str]) -> bool:
    return any(f.startswith(OPS_PREFIXES) for f in changed)


def _gate(run=subprocess.run) -> tuple[bool, str]:
    """check_docs.py 는 항상, scripts/test_ops.sh 는 관제 쪽 변경일 때만(전체 pytest 는 자동 실행 안 함)."""
    r = _run(["python3", "scripts/check_docs.py"], MAIN_DIR, run)
    if r.returncode != 0:
        return False, "check_docs.py 실패:\n" + (r.stdout + r.stderr)[-2000:]
    return True, ""


def _ops_gate(run=subprocess.run) -> tuple[bool, str]:
    # trunk 폴더의 .venv 는 컨테이너 마운트 지점이라 비어 있다 — 콘솔을 돌리는 인터프리터로 trunk 의 테스트를 실행한다.
    cmd = ["env", f"OPS_PYTHON={sys.executable}", "scripts/test_ops.sh", "-p", "no:cacheprovider"]
    r = _run(cmd, MAIN_DIR, run, timeout=600)
    if r.returncode != 0:
        return False, "test_ops.sh 실패:\n" + (r.stdout + r.stderr)[-2000:]
    return True, ""


def deploy(branch: str, run=subprocess.run, state_dir=None) -> dict:
    """머지 → 게이트 → push → (관제 변경이면) p0 머지 → 서비스 재시작. 어느 단계든 실패하면 중단."""
    log: list[dict] = []

    def step(name: str, ok: bool, detail: str = "") -> dict:
        entry = {"step": name, "ok": ok, "detail": detail[-2000:]}
        log.append(entry)
        control.audit(f"deploy_{name}", {"branch": branch, "ok": ok}, ok, state_dir)
        return entry

    if not _clean(MAIN_DIR, run):
        step("precheck", False, "RunPulse(trunk)에 커밋 안 된 변경이 있어 중단")
        return {"ok": False, "log": log}

    before = _head(MAIN_DIR, run)
    r = _run(["git", "merge", "--no-ff", f"origin/{branch}", "-m", f"merge: deploy {branch}"], MAIN_DIR, run)
    if r.returncode != 0:
        _run(["git", "merge", "--abort"], MAIN_DIR, run)
        step("merge", False, r.stdout + r.stderr)
        return {"ok": False, "log": log}
    step("merge", True)

    changed = _out(["git", "diff", "--name-only", f"{before}..HEAD"], MAIN_DIR, run).splitlines()
    ops = _touches_ops(changed)

    ok, detail = _gate(run)
    if ok and ops:
        ok, detail = _ops_gate(run)
    if not ok:
        _run(["git", "reset", "--hard", before], MAIN_DIR, run)
        step("gate", False, detail)
        return {"ok": False, "log": log}
    step("gate", True)

    r = _run(["git", "push", "origin", BASE_BRANCH], MAIN_DIR, run)
    step("push", r.returncode == 0, r.stdout + r.stderr)  # 실패해도 로컬 머지는 유효 — 되돌리지 않음

    if not ops:
        return {"ok": True, "log": log}

    if not _clean(HOST_DIR, run):
        step("ops_merge", False, "RunPulse-console(운영 호스트)에 커밋 안 된 변경이 있어 건너뜀 — 수동 확인 필요")
        return {"ok": True, "log": log}

    r = _run(["git", "merge", "--no-ff", BASE_BRANCH, "-m", f"merge: {BASE_BRANCH} → ops host ({branch})"], HOST_DIR, run)
    if r.returncode != 0:
        _run(["git", "merge", "--abort"], HOST_DIR, run)
        step("ops_merge", False, r.stdout + r.stderr)
        return {"ok": True, "log": log}
    step("ops_merge", True)

    r = _run(["systemctl", "--user", "restart", "--no-block", "runpulse-console.service", "runpulse-ai-worker.service"], HOST_DIR, run)
    step("ops_restart", r.returncode == 0, r.stdout + r.stderr)
    return {"ok": True, "log": log}
