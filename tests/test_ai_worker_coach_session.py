"""ai_worker 코치 스레드 — 상주 세션 풀 연동, ai_sessions 갱신, 퇴역·복구 (가짜 CLI)."""
import json
import sqlite3
import sys
import threading
import time
from pathlib import Path

import pytest

from src import db_coach
from src.ai_worker import main as wm
from src.ai_worker import queue_store as qs
from src.ai_worker import cli_runner as cr
from src.ai_worker import session_pool as sp
from tests.coach_db_helpers import new_running_db

FAKE = str(Path(__file__).parent / "fixtures" / "fake_claude.py")


@pytest.fixture
def env(tmp_path, monkeypatch):
    db = new_running_db(tmp_path)
    resume_flags: list[str] = []

    def fake_argv(**kw):
        sid, resume = kw.get("session_id"), kw.get("resume")
        argv = [sys.executable, FAKE]
        if sid:
            argv += ["--resume" if resume else "--session-id", sid]
        return argv + (resume_flags if resume else [])

    monkeypatch.setattr(cr, "build_argv", fake_argv)
    conn = db_coach.connect(db)
    (tmp_path / "work").mkdir()
    w = wm.Worker("u@x", db, state_dir=tmp_path / "st", work_dir=tmp_path / "work", pythonpath="/p")
    w.resume_flags = resume_flags
    yield w, conn
    w.sessions.close_all()
    conn.close()


def _turn(w, conn, prompt, **extra):
    inp = {"prompt": prompt, **extra}
    jid = qs.enqueue(conn, kind="coach", model="sonnet", input_json=json.dumps(inp), thread_key="coach:1",
                     system_ctx="rules", ctx_hash="h1")
    job = qs.claim(conn, w.worker_id, qs.now_iso())
    w.active.add(jid)
    w.run_job(job)
    r = conn.execute("SELECT * FROM ai_jobs WHERE id=?", (jid,)).fetchone()
    return r


def test_multi_turn_updates_session(env):
    w, conn = env
    r1 = _turn(w, conn, "hello")
    s1 = qs.get_session(conn, "coach:1")
    assert r1["state"] == "done" and s1["turns"] == 1 and s1["state"] == "active"
    r2 = _turn(w, conn, "again")
    s2 = qs.get_session(conn, "coach:1")
    assert r2["result_text"].startswith("turn2") and s2["turns"] == 2 and s2["session_id"] == s1["session_id"]


def test_forced_retire_new_session(env):
    w, conn = env
    _turn(w, conn, "hello")
    sid = qs.get_session(conn, "coach:1")["session_id"]
    r = _turn(w, conn, "redo", retire="regenerate", history=[{"role": "user", "content": "old"}])
    s = qs.get_session(conn, "coach:1")
    assert s["session_id"] != sid and s["turns"] == 1 and r["result_text"].startswith("turn1")
    assert "old" in r["result_text"] or r["state"] == "done"


def test_restart_resumes_active_session(env):
    w, conn = env
    _turn(w, conn, "hello")
    sid = qs.get_session(conn, "coach:1")["session_id"]
    w.sessions.close_all()
    _turn(w, conn, "after restart")
    assert qs.get_session(conn, "coach:1")["session_id"] == sid


def test_db_lock_during_turn_keeps_answer_and_order(env):
    """답 도중 다른 쓰기가 coach.db 를 잠가도: 한 번만 실행해 제 답을 저장하고, 다음 질문도 제 답을 받는다."""
    w, conn = env
    w.db_timeout = 0.1
    _turn(w, conn, "hello")
    jid = qs.enqueue(conn, kind="coach", model="sonnet", input_json=json.dumps({"prompt": "STREAM Q1"}),
                     thread_key="coach:1", ctx_hash="h1")
    job = qs.claim(conn, w.worker_id, qs.now_iso())
    w.active.add(jid)
    t = threading.Thread(target=w.run_job, args=(job,))
    t.start()
    time.sleep(0.5)
    lock = sqlite3.connect(db_coach.path_for(w.db_path), isolation_level=None)
    lock.execute("BEGIN IMMEDIATE")
    time.sleep(3.0)   # 답(약 2초)이 끝난 뒤까지 잠금
    assert t.is_alive()   # 저장을 다시 시도하는 중
    lock.execute("COMMIT")
    lock.close()
    t.join(15)
    r = conn.execute("SELECT state, result_text, attempts FROM ai_jobs WHERE id=?", (jid,)).fetchone()
    assert (r["state"], r["result_text"], r["attempts"]) == ("done", "turn2:STREAM Q1", 1)
    assert _turn(w, conn, "Q2")["result_text"] == "turn3:Q2"


def test_running_db_lock_does_not_delay_the_answer(env):
    """동기화·재계산이 running.db 를 잠근 동안에도 작업을 가져가 답을 저장한다(ADR-085)."""
    w, conn = env
    w.db_timeout = 0.1
    lock = sqlite3.connect(w.db_path, isolation_level=None)
    lock.execute("BEGIN IMMEDIATE")
    try:
        t0 = time.monotonic()
        r = _turn(w, conn, "hello")
        assert r["state"] == "done" and time.monotonic() - t0 < 10
    finally:
        lock.execute("ROLLBACK")
        lock.close()


def test_turn_without_result_marks_session_broken(env, monkeypatch):
    w, conn = env
    _turn(w, conn, "hello")
    sid = qs.get_session(conn, "coach:1")["session_id"]
    monkeypatch.setattr(sp, "INTERRUPT_GRACE_SEC", 0.5)
    monkeypatch.setitem(wm.DEADLINE_SEC, "coach", 0.5)
    r = _turn(w, conn, "DEAF")
    s = qs.get_session(conn, "coach:1")
    assert r["state"] == "failed" and r["error_reason"] == "deadline" and s["state"] == "broken"
    monkeypatch.setitem(wm.DEADLINE_SEC, "coach", 120)
    r2 = _turn(w, conn, "again")
    assert r2["state"] == "done" and qs.get_session(conn, "coach:1")["session_id"] != sid


def test_lost_transcript_replaces_the_session_row(env):
    """세션 파일이 사라진 스레드(정리·이전)는 새 세션으로 이어지고 행이 갱신된다."""
    w, conn = env
    _turn(w, conn, "hello")
    sid = qs.get_session(conn, "coach:1")["session_id"]
    w.sessions.close_all()
    w.resume_flags.append("MISSINGSESSION")
    r = _turn(w, conn, "after move")
    s = qs.get_session(conn, "coach:1")
    assert r["state"] == "done"
    assert s["session_id"] != sid and s["state"] == "active" and s["turns"] == 1
