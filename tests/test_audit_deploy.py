"""audit/deploy.py — 운영 반영 가드·병합·빌드 분기 (git/npm 은 주입한 sh 로 대체)."""
from pathlib import Path

from scripts.audit import deploy


def _sh(answers):
    log = []

    def sh(args, cwd):
        log.append(args)
        for key, val in answers.items():
            if key in " ".join(args):
                return val
        return 0, ""
    return sh, log


BASE = {"rev-parse --abbrev-ref": (0, "renew/data-architecture"), "status --porcelain": (0, ""),
        "rev-list --count": (0, "2"), "merge-base": (0, ""), "rev-parse HEAD": (0, "abc"),
        "diff --name-only": (0, "frontend/src/a.svelte\nsrc/x.py")}


def run(units=1, **over):
    sh, log = _sh({**BASE, **over})
    return deploy.run(units, sh=sh, prod=Path("/prod")), log


def test_guards_leave_everything_untouched():
    assert not run(0)[0]["ran"]
    r = run(**{"rev-parse --abbrev-ref": (0, "other")})[0]
    assert "브랜치" in r["reason"] and (r["outcome"], r["kind"]) == ("failed", "branch")
    r = run(**{"status --porcelain": (0, " M a.py")})[0]
    assert "변경" in r["reason"] and (r["outcome"], r["kind"]) == ("failed", "dirty")
    r, log = run(**{"rev-list --count": (0, "0")})
    assert not r["ran"] and not any("merge" == a[1] for a in log)


def test_diverged_and_merge_failure_report_failed():
    r, log = run(**{"merge-base": (1, "")})
    assert r["outcome"] == "failed" and "갈라짐" in r["reason"] and r["kind"] == "diverged" and not any(a[1] == "merge" for a in log)
    # ff-only 뿐 아니라 fallback real merge도 충돌(둘 다 실패)해야 비로소 사람에게 넘긴다.
    r, log = run(**{"--ff-only": (1, "x"), "--no-ff": (1, "CONFLICT")})
    assert r["kind"] == "merge" and "충돌" in r["reason"] and ["git", "merge", "--abort"] in log


def test_ff_fails_but_real_merge_succeeds_is_not_a_failure():
    """트렁크가 그 사이 전진해 ff가 안 되더라도, 충돌 없는 real merge로 풀리면 사람에게 안 넘긴다."""
    r, log = run(**{"--ff-only": (1, "diverging branches")})
    assert r["outcome"] == "done"
    assert ["git", "merge", "--ff-only", "autopilot/phase7"] in log
    assert ["git", "merge", "--no-ff", "--no-edit", "autopilot/phase7"] in log
    assert ["git", "merge", "--abort"] not in log


def test_merge_builds_frontend_only_when_changed():
    r, log = run()
    assert r["outcome"] == "done" and r["commits"] == 2 and r["prev"] == "abc" and ["npm", "run", "build"] in log
    r, log = run(**{"diff --name-only": (0, "src/x.py")})
    assert r["outcome"] == "done" and ["npm", "run", "build"] not in log
    assert run(**{"npm run build": (1, "err")})[0]["kind"] == "build"


def test_full_pytest_gates_merge_with_lf_retry():
    r, log = run(**{"pytest": (1, "F")})
    assert r["outcome"] == "failed" and "테스트" in r["reason"] and r["kind"] == "tests" and not any(a[1] == "merge" for a in log)
    assert any("--lf" in a for a in log)


def test_flaky_failure_passes_on_lf_rerun():
    calls = []

    def sh(args, cwd):
        s = " ".join(args)
        if "pytest" in s:
            calls.append(s)
            return (0, "") if "--lf" in s else (1, "F")
        return BASE.get(next((k for k in BASE if k in s), ""), (0, ""))
    r = deploy.run(1, sh=sh, prod=Path("/prod"))
    assert r["outcome"] == "done" and len(calls) == 2
