"""scripts/autopilot/git_util.find_commit — 항목 ID 커밋 판정(접두 충돌 방지 포함)."""
import subprocess

from scripts.autopilot import git_util


def _git(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)


def _repo(tmp_path):
    _git(tmp_path, "init", "-b", "base")
    _git(tmp_path, "config", "user.email", "a@b.c")
    _git(tmp_path, "config", "user.name", "t")
    return tmp_path


def test_find_commit_matches_exact_id_only(tmp_path):
    repo = _repo(tmp_path)
    _git(repo, "commit", "--allow-empty", "-m", "fix: x (AUD-aaa-10)")
    # AUD-aaa-1 은 AUD-aaa-10 에 잘못 맞으면 안 된다
    assert git_util.find_commit("AUD-aaa-1", repo) == ""
    assert git_util.find_commit("AUD-aaa-10", repo) != ""


def test_find_commit_respects_rev_range(tmp_path):
    repo = _repo(tmp_path)
    _git(repo, "commit", "--allow-empty", "-m", "feat: base (AUD-bbb-2)")
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    _git(repo, "commit", "--allow-empty", "-m", "fix: next (AUD-ccc-3)")
    assert git_util.find_commit("AUD-ccc-3", repo, f"{base}..HEAD") != ""
    assert git_util.find_commit("AUD-bbb-2", repo, f"{base}..HEAD") == ""
