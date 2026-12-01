"""코치 표를 쓰는 함수는 coach.db 를 스스로 붙인다(ADR-085) — 갓 연 running.db 연결로 부른다.

붙이기를 빠뜨리면 AI 문장처럼 오류 없이 규칙 문구로 바뀌는 곳이 있어, 값이 실제로 나오는지 확인한다.
"""
import json
import re
import sqlite3
import zipfile
from datetime import date
from pathlib import Path

import pytest

from src import db_coach
from src.ai import chat_engine, claude_queue
from src.ai import provider_claude_queue as pcq
from src.ai_worker import queue_store as qs
from src.services import (adherence_review, ai_settings_service, ai_wording, coach_activity_context, coach_async,
                          coach_consent, coach_engine_health, coach_service, coach_threads, context_episode_delete,
                          context_episodes, deep_analysis, deep_thread, export_archive, export_groups,
                          export_service, method_recommend, plan_draft)
from tests.coach_db_helpers import new_running_db

SRC = Path(__file__).resolve().parents[1] / "src"
CFG = {"ai": {"claude_queue": {"enabled": True, "uids": ["u1"]}}}
WS = date(2026, 11, 9)


@pytest.fixture
def db(tmp_path):
    return new_running_db(tmp_path)


@pytest.fixture
def fresh(db):
    """매번 새로 연 running.db 연결(coach 를 붙이지 않은 상태)."""
    opened = []

    def _open():
        conn = sqlite3.connect(db)
        opened.append(conn)
        return conn
    yield _open
    for c in opened:
        c.close()


def _coach(db, sql, args=()):
    conn = db_coach.connect(db)
    try:
        return [tuple(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


def test_every_module_with_coach_sql_attaches():
    pattern = re.compile(r"\b(?:FROM|INTO|UPDATE|JOIN)\s+(?:chat_threads|chat_messages|coach_consent|ai_jobs|"
                         r"ai_sessions|ai_worker_state|ai_outputs)\b")
    # 호출자가 coach.db 를 열었거나 붙인 연결을 받는 곳(빠뜨리면 "no such table" 로 드러난다)
    opened_by_caller = {"ai_worker/queue_store.py", "ai/queue_state.py", "services/coach_view.py"}
    missing = [str(p.relative_to(SRC)) for p in SRC.rglob("*.py")
               if pattern.search(text := p.read_text(encoding="utf-8")) and "db_coach." not in text
               and str(p.relative_to(SRC)) not in opened_by_caller]
    assert not missing, f"coach.db 를 붙이지 않고 코치 표를 쓰는 파일: {missing}"


def test_conversation_functions(fresh):
    sent = coach_service.create_thread(fresh(), "질문")
    tid, mid = sent["thread"]["id"], sent["assistant_message"]["id"]
    assert coach_service.add_message(fresh(), tid, "둘째")["created"]
    assert coach_service.get_thread(fresh(), tid)["messages"]
    assert coach_service.get_message(fresh(), mid)["status"] == "pending"
    assert coach_service.regenerate(fresh(), tid, mid)["status"] == "pending"
    assert coach_service.generate_reply(fresh(), tid, mid, "질문", config={"ai": {"provider": "rule"}})["content"]
    assert coach_threads.list_threads(fresh())[0]["id"] == tid
    assert coach_threads.list_threads_page(fresh())["threads"]
    assert coach_async.source_text(fresh(), mid)[1] == "질문"
    assert coach_async.replay_events(fresh(), mid)
    assert chat_engine._load_recent_chat(fresh(), thread_id=tid)
    assert chat_engine._with_activity_context(fresh(), tid, "x") == "x"
    assert coach_engine_health.health_summary(fresh())["consecutive_failures"] == 0
    assert ai_settings_service.usage_7d(fresh())["messages"] >= 1


def test_cancel_and_stream_use_coach_db(db, fresh):
    mid = coach_service.create_thread(fresh(), "질문")["assistant_message"]["id"]
    assert coach_async.cancel(db, mid) == "cancelled"
    assert "".join(coach_async.stream(db, mid))


def test_consent_and_activity_context(fresh):
    assert coach_consent.get_consent(fresh()) is None
    assert coach_consent.save_consent(fresh(), "claude_queue")["provider"] == "claude_queue"
    assert coach_engine_health.get_engine(fresh(), {})["consent"]["provider"] == "claude_queue"
    assert ai_wording._consent_ok(fresh()) is True
    coach_activity_context.activity_prompt_summary(fresh(), 1)


def test_queue_status_and_job(db, fresh, monkeypatch):
    conn = db_coach.connect(db)
    qs.upsert_worker_state(conn, "w", pid=1, cli_version="2", active_jobs=0, started_at=qs.now_iso())
    conn.close()
    assert claude_queue.status(fresh(), CFG, "u1")["worker_up"] is True
    monkeypatch.setattr(pcq, "uid_of", lambda c: "u1")
    assert pcq.available(fresh(), CFG) is True
    res = claude_queue.run_job(db, kind="ping", model="haiku", prompt="x", deadline_sec=1, queue_wait=0.1)
    assert res["job_id"] and _coach(db, "SELECT COUNT(*) FROM ai_jobs") == [(1,)]


def test_ai_outputs_functions(db, fresh, monkeypatch):
    adherence_review.get_cached(fresh(), WS)
    inp = {"candidates": [{"id": "a"}]}
    coach_consent.save_consent(fresh(), "claude_queue")
    assert method_recommend.get_cached_scope(fresh(), "goal:1", inp) is None
    monkeypatch.setattr("src.ai.llm_budget.global_ratio", lambda: 0.0)
    monkeypatch.setattr(pcq, "available", lambda *a: True)
    monkeypatch.setattr(pcq, "try_complete",
                        lambda *a, **k: json.dumps({"recommended": "a", "ranking": ["a"], "reasons": {"a": "좋아요"}}))
    assert method_recommend.generate_for(fresh(), {}, inp, "goal:1")["recommended"] == "a"
    assert method_recommend.get_cached_scope(fresh(), "goal:1", inp)["recommended"] == "a"
    plan_draft._put(fresh(), "h", {"state": "ready"})
    assert plan_draft.latest(fresh())["state"] == "ready"
    deep_analysis._put(fresh(), 7, "h", {"text": "t"})
    assert deep_analysis.get_cached(fresh(), 7)["text"] == "t"
    surface = ai_wording.Surface(name="call_site", guide="g", max_chars=80)
    item = ai_wording.Item("k", "오늘은 쉬어요.")
    monkeypatch.setattr(pcq, "try_complete",
                        lambda *a, **k: json.dumps([{"id": "k", "text": "오늘은 쉬어 가요."}], ensure_ascii=False))
    assert ai_wording.warm(fresh(), {}, surface, [item]) == 1
    assert ai_wording.get_cached(fresh(), surface, "k", "오늘은 쉬어요.") == "오늘은 쉬어 가요."


def test_deep_thread_start(db, monkeypatch):
    monkeypatch.setattr(coach_async, "INLINE", True)
    monkeypatch.setattr(deep_analysis, "generate", lambda *a, **k: {"state": "failed", "reason": "x"})
    mid = deep_thread.start(str(db), {}, 1)["assistant_message"]["id"]
    assert _coach(db, "SELECT status FROM chat_messages WHERE id=?", (mid,)) == [("error",)]


def test_episode_delete_removes_chat_in_coach_db_and_old_copy(db, fresh):
    coach_service.create_thread(fresh(), "지울 대화")
    conn = fresh()
    conn.execute(f"CREATE TABLE chat_messages{db_coach.LEGACY_SUFFIX} (id INTEGER, thread_id INTEGER)")
    conn.execute(f"CREATE TABLE chat_threads{db_coach.LEGACY_SUFFIX} (id INTEGER)")
    conn.execute(f"INSERT INTO chat_messages{db_coach.LEGACY_SUFFIX} VALUES (1, 1)")
    conn.execute(f"INSERT INTO chat_threads{db_coach.LEGACY_SUFFIX} VALUES (1)")
    eid = context_episodes.open_episode(conn, "illness", severity=2)
    conn.commit()
    out = context_episode_delete.delete_episode(conn, eid, chat_thread_ids=[1])
    conn.commit()
    assert out["chat_deleted"] == 2 and _coach(db, "SELECT COUNT(*) FROM chat_messages") == [(0,)]
    assert conn.execute(f"SELECT COUNT(*) FROM chat_messages{db_coach.LEGACY_SUFFIX}").fetchone() == (0,)


def test_episode_delete_keeps_chat_when_running_db_is_locked(db, fresh):
    coach_service.create_thread(fresh(), "남을 대화")
    conn = fresh()
    eid = context_episodes.open_episode(conn, "illness", severity=2)
    conn.commit()
    holder = sqlite3.connect(db, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    try:
        slow = sqlite3.connect(db, timeout=0.1)
        with pytest.raises(sqlite3.OperationalError):
            context_episode_delete.delete_episode(slow, eid, chat_thread_ids=[1])
        slow.close()
    finally:
        holder.execute("ROLLBACK")
        holder.close()
    assert _coach(db, "SELECT COUNT(*) FROM chat_messages") == [(2,)]


def test_export_job_runs_through_the_service(db, tmp_path, monkeypatch):
    coach_service.create_thread(sqlite3.connect(db), "작업으로 내보낼 대화")
    states = []
    monkeypatch.setattr(export_service, "get_db_path", lambda uid=None: db)
    monkeypatch.setattr(export_service.sync_jobs, "update_job", lambda job_id, **kw: states.append(kw))
    monkeypatch.setattr("src.utils.user_context.set_current_user", lambda uid: None)
    monkeypatch.setattr(export_archive, "check_free_space", lambda *a, **k: None)
    export_service._run("job1", "u1", None, None, ("coach",), False)
    assert states[-1]["status"] == "completed", states[-1]
    assert json.loads(states[-1]["result_json"])["row_counts"]["chat_messages"] == 2


def test_export_includes_coach_group(db, fresh, tmp_path):
    coach_service.create_thread(fresh(), "내보낼 대화")
    coach_consent.save_consent(fresh(), "claude_queue")
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    db_coach.attach(conn, read_only=True)
    out = tmp_path / "e.zip"
    info = export_archive.build_archive(conn, out, ("coach", "profile"), min_free=0)
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        conn.execute("DELETE FROM chat_messages")
    conn.close()
    assert info["row_counts"]["chat_messages"] == 2 and info["row_counts"]["coach_consent"] == 1
    assert any("chat_messages" in n for n in zipfile.ZipFile(out).namelist())
    assert "chat_messages" + db_coach.LEGACY_SUFFIX in export_groups.ALWAYS_EXCLUDED


def test_chat_works_while_running_db_is_locked(db, fresh):
    """동기화·재계산이 running.db 를 잠근 동안에도 질문 접수·답 저장이 된다(ADR-085)."""
    holder = sqlite3.connect(db, isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    try:
        conn = sqlite3.connect(db, timeout=0.1)
        sent = coach_service.create_thread(conn, "잠금 중 질문")
        view = coach_service.generate_reply(conn, sent["thread"]["id"], sent["assistant_message"]["id"],
                                            "잠금 중 질문", config={"ai": {"provider": "rule"}})
        conn.close()
        assert view["status"] == "done" and view["content"]
    finally:
        holder.execute("ROLLBACK")
        holder.close()
