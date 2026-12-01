"""코치 답의 화면 상태 = 서버 상태 (ADR-085) — 앱 실행기 + 코치 엔진(가짜 CLI)을 함께 돌려 확인한다.

대기·처리·중단·실패·자동 전환·상한·재시작 뒤 잇기·규칙 답변·재계산 표시.
"""
import json
import sqlite3
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from src import db_coach
from src.ai import chat_engine_providers, chat_engine_result, claude_queue
from src.ai_worker import cli_runner as cr
from src.ai_worker import main as wm
from src.ai_worker import queue_store as qs
from src.metrics import recompute_flag
from src.services import coach_async, coach_consent, coach_resume, coach_service
from tests.coach_db_helpers import new_running_db

FAKE = str(Path(__file__).parent / "fixtures" / "fake_claude.py")
CFG = {"ai": {"provider": "claude_queue", "claude_queue": {"enabled": True, "uids": ["u1"]}}}


@pytest.fixture
def db(tmp_path, monkeypatch):
    folder = tmp_path / "data" / "users" / "u1"
    folder.mkdir(parents=True)
    path = new_running_db(folder)
    conn = sqlite3.connect(path)
    coach_consent.save_consent(conn, "claude_queue", tools_enabled=True, fallback_enabled=False)
    conn.close()
    monkeypatch.setattr(coach_async, "INLINE", False)
    monkeypatch.setattr(coach_async, "STOP_POLL_SEC", 0.05)
    monkeypatch.setattr(claude_queue, "POLL_SEC", 0.05)
    coach_async._RUNS.clear()
    yield path
    for mid, run in list(coach_async._RUNS.items()):   # 남은 실행을 끝낸다(다음 테스트에 스레드를 넘기지 않게)
        if not run.done:
            coach_async.cancel(path, mid)
            _heartbeat_stale(path)
            _wait(lambda r=run: r.done, 15)


class Engine:
    """가짜 CLI 를 쓰는 코치 엔진을 스레드에서 돌린다."""

    def __init__(self, db, tmp, concurrency=2):
        (tmp / "work").mkdir(exist_ok=True)
        self.worker = wm.Worker("u1", db, state_dir=tmp / "st", work_dir=tmp / "work", pythonpath="/p",
                                concurrency=concurrency)
        self.db, self.stop = db, threading.Event()
        self.pool = ThreadPoolExecutor(max_workers=concurrency)
        self.thread = threading.Thread(target=self._loop)

    def _loop(self):
        conn = db_coach.connect(self.db)
        while not self.stop.is_set():
            self.worker.tick(conn, self.pool)
            time.sleep(0.05)
        conn.close()

    def start(self):
        self.beat()
        self.thread.start()
        return self

    def beat(self):
        """job 은 집지 않고 살아 있다는 표시만 남긴다."""
        conn = db_coach.connect(self.db)
        qs.upsert_worker_state(conn, self.worker.worker_id, pid=1, cli_version="2", active_jobs=0,
                               started_at=qs.now_iso())
        conn.close()

    def close(self):
        self.stop.set()
        if self.thread.is_alive():
            self.thread.join(10)
        self.worker.sessions.close_all()
        self.pool.shutdown(wait=True, cancel_futures=True)


@pytest.fixture
def engines(db, tmp_path, monkeypatch):
    def fake_argv(**kw):
        sid, resume = kw.get("session_id"), kw.get("resume")
        return [sys.executable, FAKE] + (["--resume" if resume else "--session-id", sid] if sid else [])

    monkeypatch.setattr(cr, "build_argv", fake_argv)
    made = []

    def make(**kw):
        made.append(Engine(db, tmp_path, **kw))
        return made[-1]
    yield make
    for e in made:
        e.close()


def _wait(condition, seconds=10.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.05)
    return False


def _view(db, mid):
    conn = sqlite3.connect(db)
    try:
        return coach_service.get_message(conn, mid)
    finally:
        conn.close()


def _jobs(db, mid):
    conn = db_coach.connect(db)
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM ai_jobs WHERE message_id=? ORDER BY id", (mid,))]
    finally:
        conn.close()


def _send(db, text, cfg=CFG, thread=None, start=True):
    conn = sqlite3.connect(db)
    try:
        sent = (coach_service.add_message(conn, thread, text) if thread
                else coach_service.create_thread(conn, text))
    finally:
        conn.close()
    mid = sent["assistant_message"]["id"]
    if start:
        assert coach_async.start(db, cfg, mid)
    return sent["assistant_message"]["thread_id"], mid


def _heartbeat_stale(db):
    conn = db_coach.connect(db)
    old = qs.shift(qs.now_iso(), -600)
    conn.execute("UPDATE ai_worker_state SET heartbeat_at=?", (old,))
    conn.execute("UPDATE ai_jobs SET heartbeat_at=?, claimed_at=? WHERE state='running'", (old, old))
    conn.close()


def _finished(db, mid):
    # 가짜 CLI 가 중단 요청을 놓치면 엔진이 10초 뒤 프로세스를 끝낸다(INTERRUPT_GRACE_SEC) — 그 경로까지 기다린다.
    return _wait(lambda: _view(db, mid)["status"] not in ("pending", "working"), 25)


def _progress(db, mid):
    return _view(db, mid).get("progress") or {}


def _stages(mid):
    return [e[2] for e in coach_async._RUNS[mid].events if e[1] == "stage"]


def test_answer_goes_through_the_engine(db, engines):
    engines().start()
    _, mid = _send(db, "STREAM TOOLS 안녕")
    assert _finished(db, mid)
    view = _view(db, mid)
    assert view["status"] == "done" and view["content"].startswith("turn1:") and "progress" not in view
    assert view["engine"]["provider"] == "claude_queue" and view["during_recompute"] is False
    assert [j["state"] for j in _jobs(db, mid)] == ["done"]
    assert {s.get("phase") for s in _stages(mid)} & {"queued", "working"}


def test_a_long_data_lookup_is_shown_as_such(db, engines):
    """조회를 알린 뒤 조용해도 "데이터 확인 중" 이 저장된다."""
    engines().start()
    _, mid = _send(db, "HOLDTOOL 회복 상태")
    assert _wait(lambda: _progress(db, mid).get("label") == "데이터 확인 중: get_wellness", 3.5)
    assert _finished(db, mid) and _view(db, mid)["status"] == "done"


def test_engine_off_fails_with_reason_and_no_rule_answer(db):
    _, mid = _send(db, "안녕")
    assert _finished(db, mid)
    view = _view(db, mid)
    assert view["status"] == "error" and view["content"] == ""
    assert view["engine"]["reason"] == "engine_off"
    assert view["engine"]["label"] == "답변을 만들지 못했어요 (코치 엔진 꺼짐)"
    assert view["as_of"] is None
    assert _jobs(db, mid) == []


def test_usage_limit_pause_is_a_definite_failure(db, engines):
    engine = engines()
    engine.beat()
    conn = db_coach.connect(db)
    qs.set_paused(conn, engine.worker.worker_id, qs.shift(qs.now_iso(), 900), "quota")
    conn.close()
    _, mid = _send(db, "안녕")
    assert _finished(db, mid)
    assert _view(db, mid)["engine"]["reason"] == "quota_sub"


def test_definite_failure_switches_to_consented_provider(db, monkeypatch):
    conn = sqlite3.connect(db)
    coach_consent.save_consent(conn, "claude_queue", fallback_enabled=True)
    conn.close()
    monkeypatch.setattr(chat_engine_providers, "_post",
                        lambda *a, **k: {"choices": [{"message": {"content": "다른 AI 의 답"}}]})
    cfg = {"ai": {**CFG["ai"], "gemini_api_key": "k", "fallback_order": ["gemini"]}}
    _, mid = _send(db, "안녕", cfg)
    assert _finished(db, mid)
    view = _view(db, mid)
    assert view["status"] == "done" and view["content"] == "다른 AI 의 답"
    assert view["engine"]["label"].startswith("Claude(구독) 실패(코치 엔진 꺼짐) → Gemini")


def test_waiting_does_not_switch_and_shows_why(db, engines, monkeypatch):
    called = []
    monkeypatch.setattr(chat_engine_providers, "_post", lambda *a, **k: called.append(1))
    conn = sqlite3.connect(db)
    coach_consent.save_consent(conn, "claude_queue", fallback_enabled=True)
    conn.close()
    cfg = {"ai": {**CFG["ai"], "gemini_api_key": "k", "fallback_order": ["gemini"]}}
    engines(concurrency=1).start()
    _, first = _send(db, "SLOW 첫 질문", cfg)
    assert _wait(lambda: _progress(db, first).get("phase") == "working")
    _, second = _send(db, "둘째 질문", cfg)
    assert _wait(lambda: _progress(db, second).get("reason") == "ahead")
    view = _progress(db, second)
    assert view["label"] == "대기 중 · 앞 질문을 처리하는 중" and view["limit_s"] == 600
    time.sleep(0.5)
    assert _view(db, second)["status"] == "working" and not called
    coach_async.cancel(db, first, cfg)
    assert _finished(db, second) and _view(db, second)["status"] == "done"


def test_stop_waits_until_engine_has_stopped(db, engines):
    engines().start()
    _, mid = _send(db, "SLOW 질문")
    assert _wait(lambda: _progress(db, mid).get("phase") == "working")
    assert coach_async.cancel(db, mid, CFG) == "stopping"
    assert _finished(db, mid)
    view = _view(db, mid)
    assert view["status"] == "cancelled" and view["content"] == ""
    assert [j["state"] for j in _jobs(db, mid)] == ["cancelled"]
    assert _wait(lambda: coach_async._RUNS[mid].done)
    assert any(s.get("phase") == "stopping" for s in _stages(mid))
    events = coach_async._RUNS[mid].events
    assert events[-1][1] == "done" and events[-1][2]["status"] == "cancelled"


def test_stop_while_queued_is_immediate(db, engines):
    engines().beat()   # 살아 있지만 아직 아무것도 집지 않는다
    _, mid = _send(db, "안녕")
    assert _wait(lambda: _progress(db, mid).get("phase") == "queued")
    assert coach_async.cancel(db, mid, CFG) == "cancelled"
    assert _finished(db, mid) and _view(db, mid)["status"] == "cancelled"
    assert [j["state"] for j in _jobs(db, mid)] == ["cancelled"]


def test_queued_question_survives_a_silent_engine(db, engines):
    engine = engines()
    engine.beat()
    _, mid = _send(db, "안녕")
    assert _wait(lambda: _progress(db, mid).get("phase") == "queued")
    _heartbeat_stale(db)
    assert _wait(lambda: _progress(db, mid).get("reason") == "engine_silent")
    time.sleep(0.5)
    assert _view(db, mid)["status"] == "working"
    engine.start()   # 다시 살아난 엔진이 그 질문을 처리한다
    assert _finished(db, mid) and _view(db, mid)["status"] == "done"
    assert len(_jobs(db, mid)) == 1


def test_running_job_with_silent_engine_fails(db, engines):
    engines().beat()
    _, mid = _send(db, "안녕")
    assert _wait(lambda: bool(_jobs(db, mid)))
    conn = db_coach.connect(db)
    qs.claim(conn, "dead-engine")
    conn.close()
    _heartbeat_stale(db)
    assert _finished(db, mid)
    view = _view(db, mid)
    assert view["status"] == "error" and view["engine"]["reason"] == "engine_stopped"


def test_stop_with_dead_engine_ends_as_cancelled(db, engines):
    engines().beat()
    _, mid = _send(db, "안녕")
    assert _wait(lambda: bool(_jobs(db, mid)))
    conn = db_coach.connect(db)
    qs.claim(conn, "dead-engine")
    conn.close()
    assert coach_async.cancel(db, mid, CFG) == "stopping"
    _heartbeat_stale(db)
    assert _finished(db, mid) and _view(db, mid)["status"] == "cancelled"


def test_time_limit_counts_from_the_question(db, engines, monkeypatch):
    monkeypatch.setattr(chat_engine_result, "CQ_COACH_DEADLINE", 1.0)
    engines().beat()
    _, mid = _send(db, "안녕")
    assert _finished(db, mid)
    view = _view(db, mid)
    assert view["status"] == "error" and view["engine"]["reason"] == "deadline"
    assert [j["state"] for j in _jobs(db, mid)] == ["expired"]


def _left_by_previous_process(db, text, *, finish=None):
    """앞 프로세스가 job 까지 넣고 죽은 상태 — 답은 working, job 은 대기(또는 끝남)."""
    thread, mid = _send(db, text, start=False)
    conn = db_coach.connect(db)
    conn.execute("UPDATE chat_messages SET status='working' WHERE id=?", (mid,))
    jid = qs.enqueue(conn, kind="coach", model="sonnet", message_id=mid, thread_key=f"coach:{thread}",
                     input_json=json.dumps({"prompt": text, "meta": {"sent_scope": ["보낸 범위"]}}))
    if finish:
        qs.claim(conn, "w")
        qs.finish(conn, jid, "done", result_text=finish)
    conn.close()
    return mid, jid


def test_restart_attaches_to_the_sent_job_without_sending_again(db, engines):
    mid, jid = _left_by_previous_process(db, "STREAM 이어받기")
    engines().start()
    assert coach_resume.resume_pending(db, CFG) == 1
    assert _finished(db, mid)
    view = _view(db, mid)
    assert view["status"] == "done" and view["content"].startswith("turn1:") and view["sent_scope"] == ["보낸 범위"]
    assert [j["id"] for j in _jobs(db, mid)] == [jid]
    assert coach_async._RUNS[mid].base > 0   # 앞 실행이 보낸 이벤트 id 보다 크다


def test_restart_stores_an_answer_that_already_finished_even_if_engine_is_off(db):
    mid, jid = _left_by_previous_process(db, "끝난 질문", finish="저장해 둔 답")
    events = "".join(coach_async.stream(db, mid, last_event_id=7, config=CFG))
    assert "저장해 둔 답" in events or "event: done" in events
    assert _finished(db, mid) and _view(db, mid)["content"] == "저장해 둔 답"
    assert [j["id"] for j in _jobs(db, mid)] == [jid]


def test_rule_answer_comes_after_the_ai_job_stopped(db, engines):
    engines().start()
    thread, old = _send(db, "SLOW 질문")
    assert _wait(lambda: _progress(db, old).get("phase") == "working")
    conn = sqlite3.connect(db)
    new = coach_service.regenerate(conn, thread, old)
    conn.close()
    coach_resume.start_regenerated(db, CFG, old, new, "rule", old_pending=True)
    assert _finished(db, new["id"])
    rule, before = _view(db, new["id"]), _view(db, old)
    assert before["status"] == "cancelled" and [j["state"] for j in _jobs(db, old)] == ["cancelled"]
    assert rule["status"] == "done" and rule["engine"]["status"] == "rule_by_choice" and rule["content"]
    assert rule["engine"]["label"] == "규칙 답변 (직접 선택)"
    assert _stages(new["id"])[0]["phase"] == "stopping" and _jobs(db, new["id"]) == []


def test_same_thread_next_question_waits_for_the_previous_one(db, engines):
    engines().start()
    thread, first = _send(db, "SLOW 첫 질문")
    assert _wait(lambda: _progress(db, first).get("phase") == "working")
    _, second = _send(db, "같은 대화의 다음 질문", thread=thread)
    assert _wait(lambda: _progress(db, second).get("phase") == "queued")
    time.sleep(0.5)
    assert _jobs(db, second)[0]["state"] == "queued"   # 빈 자리가 있어도 집지 않는다
    coach_async.cancel(db, first, CFG)
    assert _finished(db, second) and _view(db, second)["status"] == "done"


def test_answer_made_during_recompute_is_marked(db):
    cfg = {"ai": {"provider": "rule"}}
    with recompute_flag.running("u1"):
        _, during = _send(db, "안녕", cfg)
        assert _finished(db, during)
    _, after = _send(db, "안녕", cfg)
    assert _finished(db, after)
    assert _view(db, during)["during_recompute"] is True and _view(db, after)["during_recompute"] is False


def test_long_stream_says_bye_so_the_screen_reconnects(db):
    run = coach_async.register(1)
    run.emit("stage", {"key": "queued"})
    chunks = list(coach_async.stream(db, 1, ping_seconds=0.05, max_seconds=0.15))
    assert chunks[0].startswith("id: 1\nevent: stage") and chunks[-1] == coach_async.BYE
    run.finish()
