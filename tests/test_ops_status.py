"""앱 상태 요약(src/ops/status.py) — git 커밋 읽기, 사용자 DB 집계, 읽기 전용, 사용자 식별 값 없음 (ADR-086)."""
from __future__ import annotations

import json
import sqlite3
import threading

import pytest

from src.db_setup import SCHEMA_VERSION
from src.ops import status

SHA = "0123456789abcdef0123456789abcdef01234567"
OTHER = "fedcba9876543210fedcba9876543210fedcba98"


# ── git 커밋 읽기 ────────────────────────────────────────────────────────────

def git_dir(root, head: str, refs: dict[str, str] | None = None, packed: str = ""):
    dot = root / ".git"
    dot.mkdir(parents=True)
    (dot / "HEAD").write_text(head + "\n")
    for ref, sha in (refs or {}).items():
        (dot / ref).parent.mkdir(parents=True, exist_ok=True)
        (dot / ref).write_text(sha + "\n")
    if packed:
        (dot / "packed-refs").write_text(packed)
    return dot


def test_head_follows_a_branch_ref_to_its_commit(tmp_path):
    git_dir(tmp_path, "ref: refs/heads/renew/data-architecture", {"refs/heads/renew/data-architecture": SHA})
    assert status.read_head(tmp_path) == {"commit": SHA, "branch": "renew/data-architecture"}


def test_head_falls_back_to_packed_refs_and_ignores_peeled_lines(tmp_path):
    packed = f"# pack-refs\n{OTHER} refs/heads/other\n{SHA} refs/heads/main\n^{OTHER}\n"
    git_dir(tmp_path, "ref: refs/heads/main", packed=packed)
    assert status.read_head(tmp_path) == {"commit": SHA, "branch": "main"}


def test_a_detached_head_has_a_commit_and_no_branch(tmp_path):
    git_dir(tmp_path, SHA)
    assert status.read_head(tmp_path) == {"commit": SHA, "branch": ""}


def test_a_worktree_git_file_is_followed_to_the_common_refs(tmp_path):
    common = git_dir(tmp_path / "main", "ref: refs/heads/main", {"refs/heads/feat": OTHER})
    work = common / "worktrees" / "w"
    work.mkdir(parents=True)
    (work / "HEAD").write_text("ref: refs/heads/feat\n")
    (work / "commondir").write_text("../..\n")
    folder = tmp_path / "wt"
    folder.mkdir()
    (folder / ".git").write_text(f"gitdir: {work}\n")
    assert status.read_head(folder) == {"commit": OTHER, "branch": "feat"}


@pytest.mark.parametrize("case", ["no-git", "missing-ref", "garbage-sha", "unreadable-head"])
def test_unreadable_git_state_is_empty_not_an_error(tmp_path, case):
    if case == "missing-ref":
        git_dir(tmp_path, "ref: refs/heads/gone")
    elif case == "garbage-sha":
        git_dir(tmp_path, "ref: refs/heads/x", {"refs/heads/x": "not-a-sha"})
    elif case == "unreadable-head":
        (tmp_path / ".git").mkdir()  # HEAD 파일이 없다
    got = status.read_head(tmp_path)
    assert got["commit"] == ""


# ── 사용자 DB 집계 ───────────────────────────────────────────────────────────

def db(path, *statements):
    conn = sqlite3.connect(path)
    for sql, *args in statements:
        conn.execute(sql, *args)
    conn.commit()
    conn.close()


def make_user(root, name, *, version=None, sync=(), coach=()):
    folder = root / name
    folder.mkdir()
    if version is not None:
        db(folder / "running.db", (f"PRAGMA user_version = {version}",))
    if sync:
        db(folder / "sync_jobs.db", ("CREATE TABLE sync_jobs (id TEXT, service TEXT, status TEXT)",),
           *[("INSERT INTO sync_jobs VALUES (?, ?, ?)", (f"j{i}", s, st)) for i, (s, st) in enumerate(sync)])
    if coach:
        db(folder / "coach.db", ("CREATE TABLE ai_jobs (id INTEGER PRIMARY KEY, state TEXT)",),
           *[("INSERT INTO ai_jobs (state) VALUES (?)", (st,)) for st in coach])
    return folder


def test_counts_what_is_running_across_users_and_the_version_range(isolated_users_root):
    make_user(isolated_users_root, "alice", version=SCHEMA_VERSION,
              sync=[("garmin", "running"), ("strava", "pending"), ("garmin", "completed"),
                    ("recompute", "running"), ("recompute", "completed")],
              coach=["queued", "queued", "running", "done", "cancelled"])
    make_user(isolated_users_root, "bob", version=SCHEMA_VERSION - 1)  # 아직 이행 전, 다른 DB 는 없다
    (isolated_users_root / "Bad Name!").mkdir()  # uid 규칙 위반 폴더는 건너뛴다
    got = status.collect({"commit": SHA, "branch": "b"})
    assert got["busy"] == {"sync": 2, "recompute": 1, "ai_queued": 2, "ai_running": 1}
    assert got["db_versions"] == {"min": SCHEMA_VERSION - 1, "max": SCHEMA_VERSION, "users": 2, "unreadable": 0}
    assert got["schema_version"] == SCHEMA_VERSION and got["ok"] is True and got["commit"] == SHA


def test_an_idle_app_with_no_users_reports_zeros_and_no_versions(isolated_users_root):
    got = status.collect()
    assert got["busy"] == dict.fromkeys(("sync", "recompute", "ai_queued", "ai_running"), 0)
    assert got["db_versions"] == {"min": None, "max": None, "users": 0, "unreadable": 0}


def test_missing_files_and_missing_tables_count_as_nothing_not_as_errors(isolated_users_root):
    folder = make_user(isolated_users_root, "carol", version=SCHEMA_VERSION)
    (folder / "sync_jobs.db").write_bytes(b"")  # 열리지만 표가 없다
    got = status.collect()
    assert got["busy"]["sync"] == 0 and got["db_versions"]["unreadable"] == 0


def test_an_unopenable_database_is_counted_once_per_file_and_does_not_stop_the_rest(isolated_users_root):
    make_user(isolated_users_root, "dave", version=SCHEMA_VERSION, coach=["running"])
    broken = make_user(isolated_users_root, "erin", version=SCHEMA_VERSION)
    (broken / "sync_jobs.db").write_bytes(b"this is not sqlite" * 50)
    got = status.collect()
    assert got["db_versions"]["unreadable"] == 1  # sync 조회 2개가 같은 파일에서 실패해도 1개
    assert got["busy"]["ai_running"] == 1 and got["db_versions"]["max"] == SCHEMA_VERSION


def test_ai_job_counts_are_read_from_the_file_db_coach_names(isolated_users_root, monkeypatch):
    """coach.db 를 문자열로 박지 않고 `db_coach.path_for` 가 알려 준 파일에서 센다(ADR-085 소스 점검과 같은 취지)."""
    folder = make_user(isolated_users_root, "gina", version=SCHEMA_VERSION, coach=["queued", "running"])
    other = folder / "elsewhere.db"
    db(other, ("CREATE TABLE ai_jobs (id INTEGER PRIMARY KEY, state TEXT)",),
       *[("INSERT INTO ai_jobs (state) VALUES (?)", ("queued",)) for _ in range(3)])
    asked = []

    def fake_path_for(running_path):
        asked.append(running_path)
        return other

    monkeypatch.setattr(status.db_coach, "path_for", fake_path_for)
    got = status.collect()
    assert asked == [folder / "running.db"]
    assert (got["busy"]["ai_queued"], got["busy"]["ai_running"]) == (3, 0)  # coach.db 의 1·1 이 아니다


def test_reading_changes_nothing_on_disk(isolated_users_root):
    folder = make_user(isolated_users_root, "frank", version=SCHEMA_VERSION, sync=[("garmin", "running")],
                       coach=["queued"])

    def snapshot():
        return {p.name: (p.stat().st_size, p.stat().st_mtime_ns) for p in isolated_users_root.rglob("*") if p.is_file()}

    before = snapshot()
    status.collect()
    status.collect()
    assert snapshot() == before and not list(folder.glob("*-wal")) and not list(folder.glob("*-shm"))


def test_the_response_never_contains_user_names_or_emails(isolated_users_root):
    marker = "zz.marker+user@example.com"
    make_user(isolated_users_root, marker, version=SCHEMA_VERSION, sync=[("garmin", "running")])
    text = json.dumps(status.collect({"commit": SHA, "branch": "b"}))
    assert marker not in text and "zz.marker" not in text and "example.com" not in text


def test_threads_that_are_syncing_or_recomputing_are_counted_by_name():
    stop = threading.Event()
    threads = [threading.Thread(target=stop.wait, name=n, daemon=True)
               for n in ("bgsync-abc12345", "bgsync-def67890", "recompute-abc12345", "unrelated")]
    for t in threads:
        t.start()
    try:
        assert status.collect()["threads"] == {"sync": 2, "recompute": 1}
    finally:
        stop.set()
        for t in threads:
            t.join()
    assert status.collect()["threads"] == {"sync": 0, "recompute": 0}


def test_commit_is_what_the_process_loaded_and_head_is_the_folders_current_commit(isolated_users_root, tmp_path,
                                                                                 monkeypatch):
    git_dir(tmp_path / "app", "ref: refs/heads/main", {"refs/heads/main": OTHER})
    monkeypatch.setattr(status, "project_root", lambda: tmp_path / "app")
    got = status.collect({"commit": SHA, "branch": "main"})
    assert (got["commit"], got["head"], got["branch"]) == (SHA, OTHER, "main")  # 폴더는 새 커밋, 프로세스는 옛 코드
    assert status.collect()["commit"] == OTHER  # loaded 가 없으면 지금 값으로 대신한다
    assert got["uptime_sec"] >= 0 and got["started_at"].endswith("+00:00")
