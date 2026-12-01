"""ai_jobs 큐 저장소 — enqueue·claim·heartbeat·finish·정체 회수·만료·일시정지 (순수 SQL, 앱·워커 공유)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

STALE_SEC = 60
MAX_ATTEMPTS = 2
HEARTBEAT_FRESH_SEC = 20
DEFAULT_TTL_SEC = 600
BODY_RETENTION_DAYS = 7
TERMINAL = ("done", "failed", "cancelled", "expired")
# 처리 순서: 코치 질문 → 사용자가 누른 작업 → 배경 작업(작은 값이 먼저, ADR-085)
PRIORITY = {"coach": 1, "ping": 2, "deep_analysis": 3, "plan_draft": 3}
BACKGROUND_PRIORITY = 5


def now_iso(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def shift(iso: str, seconds: float) -> str:
    dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
    return now_iso(dt + timedelta(seconds=seconds))


def connect(db_path, timeout: float = 5.0) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=timeout, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout={int(timeout * 1000)}")
    return conn


def enqueue(conn: sqlite3.Connection, *, kind: str, model: str, input_json: str, priority: int | None = None,
            thread_key: str | None = None, system_ctx: str | None = None, ctx_hash: str | None = None,
            tools: str = "none", output_schema: str = "text", ttl_sec: int = DEFAULT_TTL_SEC,
            now: str | None = None, message_id: int | None = None) -> int:
    """대기 job 추가. priority 를 안 주면 kind 로 정한다. message_id 는 이 답을 기다리는 대화 메시지."""
    ts = now or now_iso()
    cur = conn.execute(
        "INSERT INTO ai_jobs(kind, thread_key, priority, model, system_ctx, ctx_hash, input_json, tools,"
        " output_schema, created_at, expires_at, message_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (kind, thread_key, PRIORITY.get(kind, BACKGROUND_PRIORITY) if priority is None else priority, model,
         system_ctx, ctx_hash, input_json, tools, output_schema, ts, shift(ts, ttl_sec), message_id),
    )
    return int(cur.lastrowid)


def claim(conn: sqlite3.Connection, worker_id: str, now: str | None = None,
          *, coach_only: bool = False) -> dict | None:
    """대기 job 1건을 원자적으로 집는다(단일 UPDATE…RETURNING). 없으면 None.

    같은 대화(thread_key)의 job 이 처리 중이면 그 대화의 다음 질문은 집지 않는다. coach_only 면 코치 질문만.
    """
    ts = now or now_iso()
    row = conn.execute(
        "UPDATE ai_jobs SET state='running', worker_id=?, claimed_at=?, heartbeat_at=?, progress_at=?,"
        " attempts=attempts+1, queue_ms=CAST((julianday(?)-julianday(created_at))*86400000 AS INTEGER)"
        " WHERE id=(SELECT q.id FROM ai_jobs q WHERE q.state='queued' AND q.cancel_requested=0 AND q.expires_at>?"
        " AND (? = 0 OR q.kind='coach')"
        " AND NOT EXISTS (SELECT 1 FROM ai_jobs r WHERE r.state='running' AND r.thread_key = q.thread_key)"
        " ORDER BY q.priority, q.id LIMIT 1) AND state='queued' RETURNING *",
        (worker_id, ts, ts, ts, ts, ts, 1 if coach_only else 0),
    ).fetchone()
    return dict(row) if row else None


def heartbeat(conn: sqlite3.Connection, job_ids: list[int], now: str | None = None) -> None:
    if job_ids:
        marks = ",".join("?" for _ in job_ids)
        conn.execute(f"UPDATE ai_jobs SET heartbeat_at=? WHERE state='running' AND id IN ({marks})",
                     [now or now_iso(), *job_ids])


def update_progress(conn: sqlite3.Connection, job_id: int, progress_json: str | None = None,
                    partial_text: str | None = None, now: str | None = None) -> None:
    """진행이 달라졌을 때만 저장하고 progress_at(마지막 소식)을 새로 쓴다."""
    conn.execute(
        "UPDATE ai_jobs SET progress_json=COALESCE(?1, progress_json), partial_text=COALESCE(?2, partial_text),"
        " progress_at=?3 WHERE id=?4 AND state='running' AND (COALESCE(?1, progress_json) IS NOT progress_json"
        " OR COALESCE(?2, partial_text) IS NOT partial_text)",
        (progress_json, partial_text, now or now_iso(), job_id))


def job_for_message(conn: sqlite3.Connection, message_id: int) -> dict | None:
    """대화 메시지의 답을 만드는 job(가장 새것). 없으면 None."""
    row = conn.execute("SELECT * FROM ai_jobs WHERE message_id=? ORDER BY id DESC LIMIT 1", (message_id,)).fetchone()
    return _as_dict(conn, row)


def get_job(conn: sqlite3.Connection, job_id: int) -> dict | None:
    return _as_dict(conn, conn.execute("SELECT * FROM ai_jobs WHERE id=?", (job_id,)).fetchone())


def _as_dict(conn: sqlite3.Connection, row) -> dict | None:
    """연결의 row_factory 와 무관하게 job 행을 dict 로."""
    if row is None:
        return None
    if isinstance(row, sqlite3.Row):
        return dict(row)
    names = [r[1] for r in conn.execute("PRAGMA table_info(ai_jobs)").fetchall()]
    return dict(zip(names, row))


def request_cancel(conn: sqlite3.Connection, job_id: int, now: str | None = None) -> str | None:
    """취소를 요청한다. 대기 중이면 바로 cancelled. 반환은 요청 뒤의 상태(없는 job 이면 None)."""
    conn.execute("UPDATE ai_jobs SET cancel_requested=1 WHERE id=? AND state IN ('queued','running')", (job_id,))
    conn.execute("UPDATE ai_jobs SET state='cancelled', error_reason='cancelled', finished_at=?"
                 " WHERE id=? AND state='queued'", (now or now_iso(), job_id))
    row = conn.execute("SELECT state FROM ai_jobs WHERE id=?", (job_id,)).fetchone()
    return row[0] if row else None


def close_job(conn: sqlite3.Connection, job_id: int, from_state: str, state: str, reason: str,
              now: str | None = None) -> bool:
    """앱이 상한·무응답을 확인했을 때 job 을 끝낸다 — from_state 일 때만(엔진이 먼저 끝냈으면 두지 않는다)."""
    cur = conn.execute("UPDATE ai_jobs SET state=?, error_reason=?, cancel_requested=1, finished_at=?"
                       " WHERE id=? AND state=?", (state, reason, now or now_iso(), job_id, from_state))
    return cur.rowcount == 1


def cancel_requested(conn: sqlite3.Connection, job_id: int) -> bool:
    row = conn.execute("SELECT cancel_requested FROM ai_jobs WHERE id=?", (job_id,)).fetchone()
    return bool(row and row[0])


def finish(conn: sqlite3.Connection, job_id: int, state: str, *, result_text: str | None = None,
           error_reason: str | None = None, session_id: str | None = None, tokens_in: int | None = None,
           tokens_out: int | None = None, cache_read: int | None = None, tool_calls: int | None = None,
           now: str | None = None) -> bool:
    """running → 종료 상태. 이미 종료된 job(취소 등)은 덮어쓰지 않는다."""
    if state not in TERMINAL:
        raise ValueError(f"not a terminal state: {state}")
    ts = now or now_iso()
    cur = conn.execute(
        "UPDATE ai_jobs SET state=?, result_text=?, error_reason=?, session_id=COALESCE(?, session_id),"
        " tokens_in=?, tokens_out=?, cache_read=?, tool_calls=?, finished_at=?,"
        " run_ms=CAST((julianday(?)-julianday(claimed_at))*86400000 AS INTEGER)"
        " WHERE id=? AND state='running'",
        (state, result_text, error_reason, session_id, tokens_in, tokens_out, cache_read, tool_calls,
         ts, ts, job_id))
    return cur.rowcount == 1


def recover_stale(conn: sqlite3.Connection, worker_id: str | None = None, now: str | None = None,
                  stale_sec: int = STALE_SEC) -> dict[str, int]:
    """heartbeat 가 멈춘 running job 회수. attempts<MAX 면 queued, 아니면 failed(stale).

    코치 질문과 화면이 기다리는 job(message_id)은 Claude 에 한 번만 보낸다 — 다시 넣지 않고 바로 failed(stale)
    (ADR-084·085).
    worker_id 를 주면 기동 직후처럼 그 워커의 running 행을 heartbeat 와 무관하게 전부 회수한다.
    """
    ts = now or now_iso()
    cond = "worker_id=?" if worker_id else "COALESCE(heartbeat_at, claimed_at) < ?"
    arg = worker_id if worker_id else shift(ts, -stale_sec)
    requeued = conn.execute(
        f"UPDATE ai_jobs SET state='queued', worker_id=NULL, claimed_at=NULL, heartbeat_at=NULL"
        f" WHERE state='running' AND kind!='coach' AND message_id IS NULL AND attempts<? AND {cond}",
        (MAX_ATTEMPTS, arg)).rowcount
    failed = conn.execute(
        f"UPDATE ai_jobs SET state='failed', error_reason='stale', finished_at=?"
        f" WHERE state='running' AND {cond}", (ts, arg)).rowcount
    return {"requeued": requeued, "failed": failed}


def expire_queued(conn: sqlite3.Connection, now: str | None = None) -> int:
    """만료된 queued → expired, 취소 요청된 queued → cancelled."""
    ts = now or now_iso()
    n = conn.execute("UPDATE ai_jobs SET state='expired', error_reason='deadline', finished_at=?"
                     " WHERE state='queued' AND expires_at<=?", (ts, ts)).rowcount
    n += conn.execute("UPDATE ai_jobs SET state='cancelled', finished_at=? WHERE state='queued'"
                      " AND cancel_requested=1", (ts,)).rowcount
    return n


def purge_bodies(conn: sqlite3.Connection, now: str | None = None, days: int = BODY_RETENTION_DAYS) -> int:
    """종료 job 의 본문(입력·맥락·결과)을 보존기간 뒤 비운다. 행과 토큰·지연 통계는 남긴다."""
    cutoff = shift(now or now_iso(), -days * 86400)
    return conn.execute(
        "UPDATE ai_jobs SET input_json='{}', system_ctx=NULL, result_text=NULL, partial_text=NULL"
        " WHERE state IN ('done','failed','cancelled','expired') AND finished_at<?"
        " AND (input_json!='{}' OR result_text IS NOT NULL)", (cutoff,)).rowcount


def upsert_worker_state(conn: sqlite3.Connection, worker_id: str, *, pid: int, cli_version: str,
                        active_jobs: int, started_at: str, now: str | None = None) -> None:
    conn.execute(
        "INSERT INTO ai_worker_state(worker_id, pid, cli_version, started_at, heartbeat_at, active_jobs)"
        " VALUES (?,?,?,?,?,?) ON CONFLICT(worker_id) DO UPDATE SET pid=excluded.pid,"
        " cli_version=excluded.cli_version, heartbeat_at=excluded.heartbeat_at,"
        " active_jobs=excluded.active_jobs", (worker_id, pid, cli_version, started_at, now or now_iso(),
                                              active_jobs))


def set_paused(conn: sqlite3.Connection, worker_id: str, until: str | None, error: str | None = None) -> None:
    conn.execute("UPDATE ai_worker_state SET paused_until=?, last_error=COALESCE(?, last_error)"
                 " WHERE worker_id=?", (until, error, worker_id))


def is_paused(conn: sqlite3.Connection, worker_id: str, now: str | None = None) -> bool:
    row = conn.execute("SELECT paused_until FROM ai_worker_state WHERE worker_id=?", (worker_id,)).fetchone()
    return bool(row and row[0] and row[0] > (now or now_iso()))


def worker_available(conn: sqlite3.Connection, now: str | None = None,
                     fresh_sec: int = HEARTBEAT_FRESH_SEC) -> bool:
    """앱 측 판정: 하트비트가 신선하고 일시정지가 아닌 워커가 하나라도 있는가."""
    ts = now or now_iso()
    row = conn.execute(
        "SELECT 1 FROM ai_worker_state WHERE heartbeat_at>=? AND (paused_until IS NULL OR paused_until<=?)"
        " LIMIT 1", (shift(ts, -fresh_sec), ts)).fetchone()
    return row is not None


def get_session(conn: sqlite3.Connection, thread_key: str) -> dict | None:
    row = conn.execute("SELECT * FROM ai_sessions WHERE thread_key=?", (thread_key,)).fetchone()
    return dict(row) if row else None


def save_session(conn: sqlite3.Connection, thread_key: str, *, session_id: str, model: str, ctx_hash: str | None,
                 turns: int, ctx_tokens: int, state: str = "active", retired_reason: str | None = None,
                 new_session: bool = False, now: str | None = None) -> None:
    """thread_key 의 세션 행을 upsert 한다. new_session 이면 created_at 을 갱신한다."""
    ts = now or now_iso()
    conn.execute(
        "INSERT INTO ai_sessions(thread_key, session_id, model, ctx_hash, turns, ctx_tokens, state,"
        " retired_reason, created_at, last_used_at) VALUES (?,?,?,?,?,?,?,?,?,?)"
        " ON CONFLICT(thread_key) DO UPDATE SET session_id=excluded.session_id, model=excluded.model,"
        " ctx_hash=excluded.ctx_hash, turns=excluded.turns, ctx_tokens=excluded.ctx_tokens, state=excluded.state,"
        " retired_reason=excluded.retired_reason, last_used_at=excluded.last_used_at,"
        " created_at=CASE WHEN ? THEN excluded.created_at ELSE ai_sessions.created_at END",
        (thread_key, session_id, model, ctx_hash, turns, ctx_tokens, state, retired_reason, ts, ts,
         1 if new_session else 0))


def mark_session(conn: sqlite3.Connection, thread_key: str, state: str, reason: str | None = None) -> None:
    conn.execute("UPDATE ai_sessions SET state=?, retired_reason=? WHERE thread_key=?", (state, reason, thread_key))
