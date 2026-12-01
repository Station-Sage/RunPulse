"""판 52(대화 표가 running.db 에 있던 때)의 DB 를 만든다 — coach.db 이전·되돌리기 테스트용. 옛 표 정의의 사본."""
import sqlite3
from pathlib import Path

from src.db_setup import create_tables

LEGACY_DDL = """
CREATE TABLE chat_threads (
    id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')), context_kind TEXT, context_ref TEXT, title_source TEXT DEFAULT 'auto',
    pinned INTEGER NOT NULL DEFAULT 0, deleted_at TEXT);
CREATE TABLE chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL, chip_id TEXT, ai_model TEXT, thread_id INTEGER, evidence_json TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')), status TEXT DEFAULT 'done', engine_json TEXT, as_of TEXT,
    sent_scope_json TEXT, client_msg_id TEXT, parent_message_id INTEGER, followups_json TEXT);
CREATE INDEX idx_chat_thread ON chat_messages(thread_id);
CREATE UNIQUE INDEX uq_chat_client_msg ON chat_messages(thread_id, client_msg_id) WHERE client_msg_id IS NOT NULL;
CREATE TABLE coach_consent (
    id INTEGER PRIMARY KEY DEFAULT 1 CHECK (id = 1), provider TEXT NOT NULL,
    accepted_at TEXT NOT NULL DEFAULT (datetime('now')), exclude_notes INTEGER NOT NULL DEFAULT 0,
    tools_enabled INTEGER NOT NULL DEFAULT 1, fallback_enabled INTEGER NOT NULL DEFAULT 1);
CREATE TABLE ai_jobs (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('coach','insight_polish','narrative','adherence','plan_draft','deep_analysis','ping')),
    thread_key TEXT, priority INTEGER NOT NULL DEFAULT 5,
    state TEXT NOT NULL DEFAULT 'queued' CHECK (state IN ('queued','running','done','failed','cancelled','expired')),
    model TEXT NOT NULL, system_ctx TEXT, ctx_hash TEXT, input_json TEXT NOT NULL,
    tools TEXT NOT NULL DEFAULT 'none' CHECK (tools IN ('none','read')), output_schema TEXT NOT NULL DEFAULT 'text',
    progress_json TEXT, partial_text TEXT, result_text TEXT, error_reason TEXT,
    cancel_requested INTEGER NOT NULL DEFAULT 0, attempts INTEGER NOT NULL DEFAULT 0, worker_id TEXT, session_id TEXT,
    tokens_in INTEGER, tokens_out INTEGER, cache_read INTEGER, tool_calls INTEGER, queue_ms INTEGER, run_ms INTEGER,
    created_at TEXT NOT NULL, claimed_at TEXT, heartbeat_at TEXT, finished_at TEXT, expires_at TEXT NOT NULL);
CREATE INDEX ix_ai_jobs_queue ON ai_jobs(state, priority, id);
CREATE TABLE ai_sessions (
    thread_key TEXT PRIMARY KEY, session_id TEXT NOT NULL, model TEXT NOT NULL, ctx_hash TEXT,
    turns INTEGER NOT NULL DEFAULT 0, ctx_tokens INTEGER NOT NULL DEFAULT 0,
    state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active','retired','broken')),
    retired_reason TEXT, created_at TEXT NOT NULL, last_used_at TEXT NOT NULL);
CREATE TABLE ai_worker_state (
    worker_id TEXT PRIMARY KEY, pid INTEGER, cli_version TEXT, started_at TEXT, heartbeat_at TEXT,
    active_jobs INTEGER, paused_until TEXT, last_error TEXT);
CREATE TABLE ai_outputs (
    kind TEXT NOT NULL, scope_key TEXT NOT NULL, src_hash TEXT NOT NULL, body_json TEXT NOT NULL, job_id INTEGER,
    created_at TEXT NOT NULL, PRIMARY KEY (kind, scope_key));
"""

ROWS = """
INSERT INTO chat_threads (id, title, context_kind, context_ref) VALUES (1, '첫 대화', NULL, NULL), (2, '둘째', 'activity', '7');
INSERT INTO chat_messages (id, role, content, thread_id, client_msg_id) VALUES (1, 'user', '질문', 1, 'c1');
INSERT INTO chat_messages (id, role, content, thread_id, parent_message_id, engine_json)
    VALUES (2, 'assistant', '답', 1, 1, '{"status":"ok","provider":"claude_queue"}');
INSERT INTO chat_messages (id, role, content, thread_id) VALUES (3, 'user', '지울 질문', 2);
DELETE FROM chat_messages WHERE id = 3;
INSERT INTO coach_consent (id, provider) VALUES (1, 'claude_queue');
INSERT INTO ai_jobs (id, kind, model, input_json, state, result_text, created_at, expires_at)
    VALUES (5, 'coach', 'sonnet', '{"prompt":"질문"}', 'done', '답', '2026-11-30T00:00:00.000000Z', '2026-11-30T00:10:00.000000Z');
INSERT INTO ai_sessions (thread_key, session_id, model, created_at, last_used_at) VALUES ('coach:1', 's1', 'sonnet', 'a', 'a');
INSERT INTO ai_worker_state (worker_id, heartbeat_at) VALUES ('w-old', '2026-11-30T00:00:00.000000Z');
INSERT INTO ai_outputs (kind, scope_key, src_hash, body_json, created_at) VALUES ('adherence', '2026-W46', 'h', '{}', 'x');
"""

TABLES = ("chat_threads", "chat_messages", "coach_consent", "ai_jobs", "ai_sessions", "ai_worker_state",
          "ai_outputs")


def new_legacy_db(folder, name: str = "running.db") -> Path:
    """대화 표에 내용이 있는 판 52 running.db(WAL)."""
    path = Path(folder) / name
    conn = sqlite3.connect(path)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        create_tables(conn)
        conn.executescript(LEGACY_DDL + ROWS)
        conn.execute("PRAGMA user_version = 52")
        conn.commit()
    finally:
        conn.close()
    return path


def snapshot(path, suffix: str = "", columns: dict | None = None) -> dict:
    """표 이름 → 행 목록(rowid 순). columns 를 주면 그 열만."""
    conn = sqlite3.connect(path)
    try:
        out = {}
        for t in TABLES:
            cols = (columns or {}).get(t) or [r[1] for r in conn.execute(f"PRAGMA table_info({t}{suffix})")]
            out[t] = conn.execute(f"SELECT {', '.join(cols)} FROM {t}{suffix} ORDER BY rowid").fetchall()
        return out
    finally:
        conn.close()


def legacy_columns(path) -> dict:
    conn = sqlite3.connect(path)
    try:
        return {t: [r[1] for r in conn.execute(f"PRAGMA table_info({t})")] for t in TABLES}
    finally:
        conn.close()
