"""ai_worker.main — tick/claim/settle, 쿼터 일시정지, 연속 오류 자가정지, preflight, 취소 (가짜 runner)."""
import json
import sys
import threading
import time

import pytest

from src import db_coach
from src.ai_worker import cli_runner as cr
from src.ai_worker import main as wm
from src.ai_worker import queue_store as qs
from tests.coach_db_helpers import new_running_db


@pytest.fixture
def env(tmp_path):
    db = new_running_db(tmp_path)
    conn = db_coach.connect(db)
    yield db, conn, tmp_path
    conn.close()


def _worker(db, tmp, runner, **kw):
    return wm.Worker("u@x", db, state_dir=tmp / "st", work_dir=tmp / "work", pythonpath="/p",
                     runner=runner, **kw)


def _ok(argv, **k):
    return cr.RunResult(text="안녕", session_id="S", got_result=True, tokens_in=3, tokens_out=2)


def _job(conn, **kw):
    d = dict(kind="ping", model="haiku", input_json=json.dumps({"prompt": "hi"}))
    d.update(kw)
    return qs.enqueue(conn, **d)


def _row(conn, jid):
    return conn.execute("SELECT * FROM ai_jobs WHERE id=?", (jid,)).fetchone()


def test_tick_runs_job_done(env):
    db, conn, tmp = env
    jid = _job(conn)
    w = _worker(db, tmp, _ok)
    assert w.tick(conn) == 1
    r = _row(conn, jid)
    assert (r["state"], r["result_text"], r["tokens_out"]) == ("done", "안녕", 2)
    assert qs.worker_available(conn)


def test_concurrency_limit(env):
    db, conn, tmp = env
    for _ in range(3):
        _job(conn)
    w = _worker(db, tmp, _ok, concurrency=2)
    w.active.update({998, 999})
    assert w.tick(conn) == 0


def test_quota_pauses_and_fails_job(env):
    db, conn, tmp = env
    jid = _job(conn)
    w = _worker(db, tmp, lambda a, **k: cr.RunResult(quota=True, is_error=True, got_result=True))
    w.tick(conn)
    assert _row(conn, jid)["error_reason"] == "quota_sub"
    assert qs.is_paused(conn, w.worker_id)
    _job(conn)
    assert w.tick(conn) == 0  # paused


def test_self_pause_after_consecutive_errors(env):
    db, conn, tmp = env
    w = _worker(db, tmp, lambda a, **k: cr.RunResult(is_error=True, error_reason="no_result_rc1"))
    for _ in range(wm.SELF_PAUSE_AFTER):
        _job(conn)
        w.tick(conn)
    assert qs.is_paused(conn, w.worker_id)


def test_cancel_marks_cancelled(env):
    db, conn, tmp = env
    jid = _job(conn)
    w = _worker(db, tmp, lambda a, **k: cr.RunResult(is_error=True, error_reason="cancelled"))
    w.tick(conn)
    assert _row(conn, jid)["state"] == "cancelled"


def test_bad_input_fails_without_retry(env):
    db, conn, tmp = env
    jid = _job(conn, input_json="{not json")
    w = _worker(db, tmp, _ok)
    w.tick(conn)
    r = _row(conn, jid)
    assert r["state"] == "failed" and r["error_reason"].startswith("bad_job")


def test_read_job_builds_mcp_config_with_uid(env):
    db, conn, tmp = env
    seen = {}

    def runner(argv, **k):
        seen["argv"] = argv
        return _ok(argv)

    _job(conn, tools="read", system_ctx="ctx", input_json=json.dumps({"prompt": "q", "allowed_tools": ["get_wellness"]}))
    w = _worker(db, tmp, runner)
    w.tick(conn)
    a = seen["argv"]
    assert a[a.index("--allowedTools") + 1] == "mcp__runpulse__get_wellness"
    cfg = json.loads(open(a[a.index("--mcp-config") + 1]).read())
    assert cfg["mcpServers"]["runpulse"]["env"]["RUNPULSE_USER_ID"] == "u@x"
    assert "--system-prompt-file" in a


def test_preflight_cli_missing(env):
    db, conn, tmp = env
    assert _worker(db, tmp, _ok, claude_bin="/nonexistent/claude").preflight().startswith("cli_missing")


def test_preflight_work_dir_must_be_empty(env, tmp_path):
    db, conn, tmp = env
    fake = tmp / "claude"
    fake.write_text("#!/bin/sh\necho '2.1.310 (Claude Code)'\n")
    fake.chmod(0o755)
    w = _worker(db, tmp, _ok, claude_bin=str(fake))
    assert w.preflight() is None and w.cli_version == "2.1.310"
    (tmp / "work" / "junk").write_text("x")
    assert w.preflight().startswith("work_dir_not_empty")


def test_preflight_version_unsupported(env):
    db, conn, tmp = env
    fake = tmp / "claude"
    fake.write_text("#!/bin/sh\necho '3.0.0'\n")
    fake.chmod(0o755)
    assert _worker(db, tmp, _ok, claude_bin=str(fake)).preflight().startswith("cli_version_unsupported")


def test_preflight_token_file(env, monkeypatch):
    db, conn, tmp = env
    fake = tmp / "claude"
    fake.write_text("#!/bin/sh\necho '2.1.332 (Claude Code)'\n")
    fake.chmod(0o755)
    token = tmp / "token"
    monkeypatch.setenv("CQ_TOKEN_FILE", str(token))
    w = _worker(db, tmp, _ok, claude_bin=str(fake))
    assert w.preflight().startswith("token_unavailable")
    token.write_text("tok\n")
    assert w.preflight() is None
    assert _worker(db, tmp, _ok)._env()["CLAUDE_CODE_OAUTH_TOKEN"] == "tok"


def _fake_cli(tmp):
    fake = tmp / "claude"
    fake.write_text("#!/bin/sh\necho '2.1.332 (Claude Code)'\n")
    fake.chmod(0o755)
    return str(fake)


def test_preflight_refuses_without_live_coach_db_and_does_not_create_it(tmp_path, capsys):
    running = tmp_path / "running.db"
    running.write_bytes(b"")
    w = _worker(running, tmp_path, _ok, claude_bin=_fake_cli(tmp_path))
    assert w.preflight().startswith("coach_db_not_ready")
    assert w.serve() == 2 and "preflight failed" in capsys.readouterr().err
    assert not db_coach.path_for(running).exists()


def test_preflight_requires_readable_running_db(tmp_path):
    w = _worker(tmp_path / "running.db", tmp_path, _ok, claude_bin=_fake_cli(tmp_path))
    assert w.preflight().startswith("db_not_readable")


def test_preflight_failure_is_recorded_when_coach_db_is_ready(env, tmp_path):
    db, conn, tmp = env
    w = _worker(db, tmp, _ok, claude_bin="/nonexistent/claude")
    assert w.serve() == 2
    row = conn.execute("SELECT last_error FROM ai_worker_state WHERE worker_id=?", (w.worker_id,)).fetchone()
    assert row["last_error"].startswith("preflight:cli_missing")


def test_preflight_does_not_need_write_access_to_running_db(env):
    db, conn, tmp = env
    db.chmod(0o444)
    try:
        assert _worker(db, tmp, _ok, claude_bin=_fake_cli(tmp)).preflight() is None
    finally:
        db.chmod(0o644)


class _Pool:
    """집기만 확인하는 풀 — 실행하지 않아 job 이 처리 중으로 남는다."""

    def __init__(self):
        self.jobs = []

    def submit(self, fn, job):
        self.jobs.append(job)


def test_one_slot_is_kept_for_coach_questions(env):
    db, conn, tmp = env
    for _ in range(3):
        _job(conn, kind="narrative")
    w = _worker(db, tmp, _ok, concurrency=2)
    pool = _Pool()
    assert w.tick(conn, pool) == 1 and [j["kind"] for j in pool.jobs] == ["narrative"]
    _job(conn, kind="coach")
    assert w.tick(conn, pool) == 1 and pool.jobs[-1]["kind"] == "coach"
    assert w.tick(conn, pool) == 0


def test_two_coach_questions_may_use_both_slots(env):
    db, conn, tmp = env
    _job(conn, kind="coach")
    _job(conn, kind="coach")
    w = _worker(db, tmp, _ok, concurrency=2)
    pool = _Pool()
    assert w.tick(conn, pool) == 2


def test_tick_without_claim_only_beats(env):
    db, conn, tmp = env
    jid = _job(conn)
    w = _worker(db, tmp, _ok)
    assert w.tick(conn, claim=False) == 0 and _row(conn, jid)["state"] == "queued" and qs.worker_available(conn)


def test_deadline_is_capped_by_expiry():
    now = qs.now_iso()
    assert wm.deadline_of({"kind": "coach", "expires_at": qs.shift(now, 600)}) > 590
    assert 25 < wm.deadline_of({"kind": "coach", "expires_at": qs.shift(now, 30)}) <= 30
    assert wm.deadline_of({"kind": "deep_analysis", "expires_at": qs.shift(now, 600)}) == 240
    assert wm.deadline_of({"kind": "coach", "expires_at": qs.shift(now, -5)}) == 1.0


def test_heartbeat_continues_while_finishing_after_stop_signal(env, monkeypatch):
    db, conn, tmp = env
    release = threading.Event()

    def slow(argv, **k):
        release.wait(20)
        return _ok(argv)

    jid = _job(conn)
    monkeypatch.setattr(wm, "POLL_SEC", 0.05)
    monkeypatch.setattr(wm, "HEARTBEAT_SEC", 0.1)
    w = _worker(db, tmp, slow, claude_bin=_fake_cli(tmp))
    t = threading.Thread(target=w.serve)
    t.start()
    try:
        _until(lambda: _row(conn, jid)["state"] == "running")
        w.stop.set()
        first = _row(conn, jid)["heartbeat_at"]
        _until(lambda: _row(conn, jid)["heartbeat_at"] > first)
        late = _job(conn)
        time.sleep(0.3)
        assert t.is_alive() and _row(conn, late)["state"] == "queued"   # 새 작업은 집지 않는다
    finally:
        release.set()
        t.join(10)
    assert not t.is_alive() and _row(conn, jid)["state"] == "done"


def _until(condition, seconds=10.0):
    end = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < end, "시간 안에 조건이 맞지 않음"
        time.sleep(0.05)


def test_one_shot_run_reports_progress_even_if_output_stops(tmp_path):
    tool = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "mcp__runpulse__get_wellness"}]}}
    script = f"import sys, time; print({json.dumps(json.dumps(tool))}, flush=True); time.sleep(2.5)"
    seen = []
    cr.run([sys.executable, "-c", script], prompt="", cwd=str(tmp_path), env=None, deadline_sec=20,
           on_progress=lambda res: seen.append((time.monotonic(), list(res.tool_names))))
    assert seen and seen[0][1] == ["get_wellness"] and time.monotonic() - seen[0][0] > 0.8   # 끝나기 전에
