"""ai_worker.job_io — 결과 저장 재시도, 진행 기록·취소 확인은 잠금에도 오류를 올리지 않는다."""
import sqlite3
import time

import pytest

from src.ai_worker import cli_runner as cr
from src.ai_worker import job_io as jio
from src.ai_worker import queue_store as qs
from src.db_schema_v48 import ensure_v48


def test_retry_locked_retries_until_unlocked():
    calls = []

    def fn():
        calls.append(1)
        if len(calls) < 3:
            raise sqlite3.OperationalError("database is locked")
        return "ok"
    assert jio.retry_locked(fn, pause_sec=0) == "ok" and len(calls) == 3


def test_retry_locked_gives_up_at_limit_and_passes_other_errors():
    def locked():
        raise sqlite3.OperationalError("database is locked")
    with pytest.raises(sqlite3.OperationalError):
        jio.retry_locked(locked, limit_sec=0, pause_sec=0)

    calls = []

    def broken():
        calls.append(1)
        raise sqlite3.OperationalError("no such table: x")
    with pytest.raises(sqlite3.OperationalError):
        jio.retry_locked(broken, pause_sec=0)
    assert len(calls) == 1


def test_reporter_does_not_raise_or_wait_while_locked(tmp_path):
    db = tmp_path / "r.db"
    c = qs.connect(db)
    c.execute("PRAGMA journal_mode=WAL")
    ensure_v48(c)
    jid = qs.enqueue(c, kind="coach", model="sonnet", input_json="{}")
    qs.claim(c, "w")
    c.execute("UPDATE ai_jobs SET cancel_requested=1 WHERE id=?", (jid,))
    rep = jio.Reporter(db, jid)
    c.execute("BEGIN IMMEDIATE")
    t0 = time.monotonic()
    rep.progress(cr.RunResult(partial_text="abc"))
    assert rep.cancelled() is True   # 읽기는 잠금 중에도 된다
    assert time.monotonic() - t0 < 2
    c.execute("COMMIT")
    rep.progress(cr.RunResult(partial_text="abc"))
    assert c.execute("SELECT partial_text FROM ai_jobs WHERE id=?", (jid,)).fetchone()[0] == "abc"
    rep.close()
    c.close()
