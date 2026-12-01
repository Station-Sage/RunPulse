"""queue_state — 저장된 job·하트비트에서 화면 상태를 만들고 상한·무응답을 마감한다 (ADR-085)."""
import pytest

from src import db_coach
from src.ai import queue_state as st
from src.ai_worker import queue_store as qs
from src.metrics import recompute_flag
from tests.coach_db_helpers import new_running_db


@pytest.fixture
def c(tmp_path):
    conn = db_coach.connect(new_running_db(tmp_path))
    yield conn
    conn.close()


def _beat(c, **kw):
    t = kw.pop("now", qs.now_iso())
    qs.upsert_worker_state(c, "w", pid=1, cli_version="2", active_jobs=0, started_at=t, now=t)


def _job(c, kind="coach", **kw):
    return qs.enqueue(c, kind=kind, model="m", input_json="{}", **kw)


def test_engine_trouble(c):
    assert st.engine_trouble(c) == "engine_off"
    _beat(c)
    assert st.engine_trouble(c) is None
    qs.set_paused(c, "w", qs.shift(qs.now_iso(), 60), "consecutive_errors")
    assert st.engine_trouble(c) == "engine_paused"
    qs.set_paused(c, "w", qs.shift(qs.now_iso(), 60), "quota")
    assert st.engine_trouble(c) == "quota_sub"


def test_describe_queued_reasons(c):
    mine = _job(c)
    assert st.describe(c, qs.get_job(c, mine))["label"] == "대기 중 · 코치 엔진 응답 없음"
    _beat(c)
    assert st.describe(c, qs.get_job(c, mine))["label"] == "대기 중"
    bg = _job(c, "narrative")
    c.execute("UPDATE ai_jobs SET state='running' WHERE id=?", (bg,))
    assert st.describe(c, qs.get_job(c, mine))["reason"] == "background"
    other = _job(c)
    c.execute("UPDATE ai_jobs SET state='running' WHERE id=?", (other,))
    view = st.describe(c, qs.get_job(c, mine))
    assert view["reason"] == "ahead" and view["phase"] == "queued" and view["limit_s"] == 600


def test_describe_working_and_stopping(c):
    jid = _job(c)
    qs.claim(c, "w")
    assert st.describe(c, qs.get_job(c, jid))["label"] == "답 작성 중"
    qs.update_progress(c, jid, progress_json='{"tools": ["get_wellness"], "phase": "tool"}')
    view = st.describe(c, qs.get_job(c, jid))
    assert view["label"] == "데이터 확인 중: get_wellness" and view["tool"] == "get_wellness" and view["news"]
    qs.update_progress(c, jid, progress_json='{"tools": ["get_wellness"], "phase": "text"}')
    assert st.describe(c, qs.get_job(c, jid))["label"] == "답 작성 중"
    qs.request_cancel(c, jid)
    assert st.describe(c, qs.get_job(c, jid))["label"] == "중단하는 중"
    qs.finish(c, jid, "cancelled")
    assert st.describe(c, qs.get_job(c, jid)) is None and st.describe(c, None) is None


def test_enforce_limits(c):
    t0 = qs.now_iso()
    queued = _job(c, now=t0)
    st.enforce_limits(c, queued, qs.shift(t0, 599))
    assert qs.get_job(c, queued)["state"] == "queued"   # 엔진이 없어도 상한까지 기다린다
    st.enforce_limits(c, queued, qs.shift(t0, 601))
    assert (qs.get_job(c, queued)["state"], qs.get_job(c, queued)["error_reason"]) == ("expired", "deadline")
    running = _job(c, now=t0)
    qs.claim(c, "w", now=t0)
    st.enforce_limits(c, running, qs.shift(t0, 59))
    assert qs.get_job(c, running)["state"] == "running"
    qs.heartbeat(c, [running], now=qs.shift(t0, 620))
    st.enforce_limits(c, running, qs.shift(t0, 629))
    assert qs.get_job(c, running)["state"] == "running"   # 상한 뒤 30초는 엔진이 끝낼 시간
    st.enforce_limits(c, running, qs.shift(t0, 631))
    assert qs.get_job(c, running)["error_reason"] == "deadline"
    st.enforce_limits(c, 999)


def test_failure_reason_codes():
    assert st.failure_reason("stale") == "engine_stopped" and st.failure_reason("expired") == "deadline"
    assert st.failure_reason("no_result_rc1") == "engine_error" and st.failure_reason(None) == "engine_error"


def test_recompute_flag():
    before = recompute_flag.mark("flag-user")
    assert before[0] is False and not recompute_flag.overlapped("flag-user", before)
    with recompute_flag.running("flag-user"):
        inside = recompute_flag.mark("flag-user")
        assert inside[0] and recompute_flag.overlapped("flag-user", before)
        assert not recompute_flag.overlapped("someone-else", recompute_flag.mark("someone-else"))
    assert recompute_flag.overlapped("flag-user", inside) and recompute_flag.overlapped("flag-user", before)
    assert not recompute_flag.overlapped("flag-user", recompute_flag.mark("flag-user"))
