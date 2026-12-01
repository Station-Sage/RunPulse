"""coach.db 의 표 정의 — 대화(chat_*)·전송 동의(coach_consent)·AI 작업(ai_*) 7개 (ADR-085).

`schema` 는 표를 만들 DB 이름이다: coach.db 를 직접 연 연결은 "main", running.db·메모리 DB 에 붙인 쪽은 "coach".
"""
from __future__ import annotations

import sqlite3

from src.db_schema_v48 import AI_JOB_KINDS, AI_JOB_STATES

TABLES = ("chat_threads", "chat_messages", "coach_consent", "ai_jobs", "ai_sessions", "ai_worker_state",
          "ai_outputs")
AUTOINCREMENT_TABLES = ("chat_threads", "chat_messages")   # 지운 id 를 다시 쓰지 않는다 — 이전 때 다음 번호도 옮긴다


def _in(vals: tuple[str, ...]) -> str:
    return ",".join(f"'{v}'" for v in vals)


def _statements(s: str) -> tuple[str, ...]:
    return (
        f"""CREATE TABLE IF NOT EXISTS {s}.chat_threads (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT,
            created_at TEXT DEFAULT (datetime('now')), updated_at TEXT DEFAULT (datetime('now')),
            context_kind TEXT, context_ref TEXT, title_source TEXT DEFAULT 'auto',
            pinned INTEGER NOT NULL DEFAULT 0, deleted_at TEXT
        )""",
        f"""CREATE TABLE IF NOT EXISTS {s}.chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
            content TEXT NOT NULL, chip_id TEXT, ai_model TEXT, thread_id INTEGER, evidence_json TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            status TEXT DEFAULT 'done', engine_json TEXT, as_of TEXT, sent_scope_json TEXT,
            client_msg_id TEXT, parent_message_id INTEGER, followups_json TEXT
        )""",
        f"CREATE INDEX IF NOT EXISTS {s}.idx_chat_thread ON chat_messages(thread_id)",
        f"CREATE UNIQUE INDEX IF NOT EXISTS {s}.uq_chat_client_msg"
        " ON chat_messages(thread_id, client_msg_id) WHERE client_msg_id IS NOT NULL",
        f"""CREATE TABLE IF NOT EXISTS {s}.coach_consent (
            id INTEGER PRIMARY KEY DEFAULT 1 CHECK (id = 1), provider TEXT NOT NULL,
            accepted_at TEXT NOT NULL DEFAULT (datetime('now')),
            exclude_notes INTEGER NOT NULL DEFAULT 0, tools_enabled INTEGER NOT NULL DEFAULT 1,
            fallback_enabled INTEGER NOT NULL DEFAULT 1
        )""",
        f"""CREATE TABLE IF NOT EXISTS {s}.ai_jobs (
            id INTEGER PRIMARY KEY,
            kind TEXT NOT NULL CHECK (kind IN ({_in(AI_JOB_KINDS)})),
            thread_key TEXT,
            priority INTEGER NOT NULL DEFAULT 5,
            state TEXT NOT NULL DEFAULT 'queued' CHECK (state IN ({_in(AI_JOB_STATES)})),
            model TEXT NOT NULL,
            system_ctx TEXT, ctx_hash TEXT,
            input_json TEXT NOT NULL,
            tools TEXT NOT NULL DEFAULT 'none' CHECK (tools IN ('none','read')),
            output_schema TEXT NOT NULL DEFAULT 'text',
            progress_json TEXT, partial_text TEXT,
            result_text TEXT, error_reason TEXT,
            cancel_requested INTEGER NOT NULL DEFAULT 0,
            attempts INTEGER NOT NULL DEFAULT 0, worker_id TEXT, session_id TEXT,
            tokens_in INTEGER, tokens_out INTEGER, cache_read INTEGER, tool_calls INTEGER,
            queue_ms INTEGER, run_ms INTEGER,
            created_at TEXT NOT NULL, claimed_at TEXT, heartbeat_at TEXT, finished_at TEXT,
            expires_at TEXT NOT NULL,
            message_id INTEGER, progress_at TEXT
        )""",
        f"CREATE INDEX IF NOT EXISTS {s}.ix_ai_jobs_queue ON ai_jobs(state, priority, id)",
        f"CREATE INDEX IF NOT EXISTS {s}.ix_ai_jobs_message ON ai_jobs(message_id)",
        f"""CREATE TABLE IF NOT EXISTS {s}.ai_sessions (
            thread_key TEXT PRIMARY KEY, session_id TEXT NOT NULL, model TEXT NOT NULL, ctx_hash TEXT,
            turns INTEGER NOT NULL DEFAULT 0, ctx_tokens INTEGER NOT NULL DEFAULT 0,
            state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active','retired','broken')),
            retired_reason TEXT, created_at TEXT NOT NULL, last_used_at TEXT NOT NULL
        )""",
        f"""CREATE TABLE IF NOT EXISTS {s}.ai_worker_state (
            worker_id TEXT PRIMARY KEY, pid INTEGER, cli_version TEXT, started_at TEXT,
            heartbeat_at TEXT, active_jobs INTEGER, paused_until TEXT, last_error TEXT
        )""",
        f"""CREATE TABLE IF NOT EXISTS {s}.ai_outputs (
            kind TEXT NOT NULL, scope_key TEXT NOT NULL, src_hash TEXT NOT NULL,
            body_json TEXT NOT NULL, job_id INTEGER, created_at TEXT NOT NULL,
            PRIMARY KEY (kind, scope_key)
        )""",
    )


def create(conn: sqlite3.Connection, schema: str = "main") -> None:
    """7개 표와 인덱스를 보장한다. 멱등, commit 은 호출자."""
    for sql in _statements(schema):
        conn.execute(sql)
