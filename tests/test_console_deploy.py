"""배포(C5) — 머지·게이트·push·p0 반영·서비스 재시작을 run() 가짜로 검증(실제 git/systemctl 미호출)."""
import sys
from types import SimpleNamespace

from scripts.console import deploy


def _r(stdout: str = "", returncode: int = 0) -> SimpleNamespace:
    return SimpleNamespace(stdout=stdout, stderr="", returncode=returncode)


def fake_run(table: dict):
    """cmd[0](+cmd[1]) 로 매칭하는 가짜 subprocess.run. 못 찾으면 성공·빈 출력."""
    def run(cmd, cwd=None, **kw):
        key = cmd[0] if cmd[0].startswith("scripts/") else " ".join(cmd[:2])
        return table.get(key, _r())
    return run


def test_candidates_filters_base_zero_ahead_symbolic_head_and_ops_host():
    # 심볼릭 origin/HEAD는 %(symref)가 채워져 나온다 — 이게 "origin"으로 오인되던 실제 버그 재현.
    # ops/autopilot-host는 RunPulse-console이 지금 올라탄 브랜치라 HOST_DIR의 rev-parse로 걸러진다.
    refs = (
        "refs/remotes/origin/HEAD refs/remotes/origin/renew/data-architecture\n"
        "refs/remotes/origin/renew/data-architecture \n"
        "refs/remotes/origin/feat/x \n"
        "refs/remotes/origin/ops/autopilot-host \n"
    )

    def run2(cmd, cwd=None, **kw):
        if cmd[:2] == ["git", "rev-parse"]:
            return _r("ops/autopilot-host\n")
        if cmd[:2] == ["git", "for-each-ref"]:
            return _r(refs)
        if cmd[:2] == ["git", "rev-list"]:
            return _r("3\n") if cmd[-1].endswith("feat/x") else _r("0\n")
        if cmd[:2] == ["git", "log"]:
            return _r("feat: 작업\n")
        return _r()

    out = deploy.candidates(run=run2)
    assert len(out) == 1 and out[0]["branch"] == "feat/x" and out[0]["ahead"] == 3


def test_preview_detects_ops_paths():
    def run(cmd, cwd=None, **kw):
        if cmd[:2] == ["git", "diff"] and "--stat" in cmd:
            return _r(" src/a.py | 1 +\n")
        if cmd[:2] == ["git", "diff"]:
            return _r("scripts/console/server.py\nsrc/a.py\n")
        if cmd[:2] == ["git", "log"]:
            return _r("abc123 fix: x\n")
        return _r()

    p = deploy.preview("feat/x", run=run)
    assert p["ops"] is True and p["commits"] == ["abc123 fix: x"]


def test_deploy_blocks_on_dirty_trunk(tmp_path):
    run = fake_run({"git status": _r(" M file.py\n")})
    r = deploy.deploy("feat/x", run=run, state_dir=tmp_path)
    assert r["ok"] is False and r["log"][0]["step"] == "precheck"


def test_deploy_aborts_merge_conflict(tmp_path):
    calls = []

    def run(cmd, cwd=None, **kw):
        calls.append(cmd)
        if cmd[:2] == ["git", "status"]:
            return _r("")
        if cmd[:2] == ["git", "merge"] and "--abort" not in cmd:
            return _r("CONFLICT", returncode=1)
        return _r()

    r = deploy.deploy("feat/x", run=run, state_dir=tmp_path)
    assert r["ok"] is False
    assert [s["step"] for s in r["log"]] == ["merge"]
    assert ["git", "merge", "--abort"] in calls


def test_deploy_resets_on_gate_failure(tmp_path):
    def run(cmd, cwd=None, **kw):
        if cmd[:2] == ["git", "status"]:
            return _r("")
        if cmd[:2] == ["git", "merge"]:
            return _r()
        if cmd[0] == "python3":
            return _r("docs mismatch", returncode=1)
        if cmd[:2] == ["git", "diff"]:
            return _r("src/a.py\n")
        return _r()

    r = deploy.deploy("feat/x", run=run, state_dir=tmp_path)
    assert r["ok"] is False
    assert [s["step"] for s in r["log"]] == ["merge", "gate"]


def test_deploy_success_without_ops_skips_p0(tmp_path):
    def run(cmd, cwd=None, **kw):
        if cmd[:2] == ["git", "status"]:
            return _r("")
        if cmd[:2] == ["git", "diff"]:
            return _r("src/a.py\n")  # ops 아님
        return _r()

    r = deploy.deploy("feat/x", run=run, state_dir=tmp_path)
    steps = [s["step"] for s in r["log"]]
    assert r["ok"] is True and steps == ["merge", "gate", "push"]


def test_deploy_success_with_ops_merges_p0_and_restarts(tmp_path):
    calls = []

    def run(cmd, cwd=None, **kw):
        calls.append((cmd, cwd))
        if cmd[:2] == ["git", "status"]:
            return _r("")  # 둘 다 clean
        if cmd[:2] == ["git", "diff"]:
            return _r("scripts/console/server.py\n")
        return _r()

    r = deploy.deploy("feat/x", run=run, state_dir=tmp_path)
    steps = [s["step"] for s in r["log"]]
    assert r["ok"] is True and steps == ["merge", "gate", "push", "ops_merge", "ops_restart"]
    restart = [c for c, cwd in calls if c[:2] == ["systemctl", "--user"]]
    assert restart and "runpulse-console.service" in restart[0]


def test_deploy_skips_p0_when_host_dirty(tmp_path):
    def run(cmd, cwd=None, **kw):
        if cmd[:2] == ["git", "status"]:
            return _r(" M live.md") if cwd == deploy.HOST_DIR else _r("")
        if cmd[:2] == ["git", "diff"]:
            return _r("scripts/autopilot/queue.py\n")
        return _r()

    r = deploy.deploy("feat/x", run=run, state_dir=tmp_path)
    steps = [s["step"] for s in r["log"]]
    assert r["ok"] is True and steps == ["merge", "gate", "push", "ops_merge"]
    assert r["log"][-1]["ok"] is False


def test_ops_gate_runs_trunk_tests_with_console_interpreter():
    calls = []

    def run(cmd, cwd=None, **kw):
        calls.append((cmd, cwd, kw.get("timeout")))
        return _r()

    assert deploy._ops_gate(run) == (True, "")
    cmd, cwd, timeout = calls[0]
    assert cmd[:3] == ["env", f"OPS_PYTHON={sys.executable}", "scripts/test_ops.sh"]
    assert cwd == deploy.MAIN_DIR and timeout >= 300


def test_audit_changes_count_as_ops():
    assert deploy._touches_ops(["scripts/audit/loop.py"])
    assert not deploy._touches_ops(["audit/reports/a.json", "src/a.py"])
