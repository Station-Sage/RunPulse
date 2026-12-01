"""Coach 비동기 답변 실행기 — 워커 스레드·메시지별 이벤트 로그·중단·SSE 직렬화 (design §6.2, §7.1, ADR-085).

POST가 pending 행을 만들고 start()로 워커를 띄우면, GET /coach/messages/:id/stream 이 이벤트 로그를 읽는다.
이벤트: stage(진행 상태) · error(실패·옛 규칙 대체 사유) · delta · evidence · done · bye(서버가 연결을 닫음 — 다시 잇기).
로그는 프로세스 메모리에만 있다. 앱이 다시 뜨면 `coach_resume` 가 저장된 AI 작업에 다시 붙고, 끝난 답은 DB 행에서
같은 이벤트를 만든다(replay_events). 현재 provider는 비스트리밍이라 delta는 완성된 답변을 잘라 보낸 것이다.
"""
from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from pathlib import Path

from src import db_coach
from src.ai import queue_state
from src.ai_worker import queue_store as qs
from src.services import coach_service
from src.services.coach_view import replay_events

log = logging.getLogger(__name__)

PING_SECONDS = 15
STREAM_MAX_SEC = 90     # 한 연결이 요청 스레드(gunicorn 8개)를 오래 쥐지 않게 — 화면이 마지막 id 부터 다시 잇는다
STOP_WAIT_SEC = 90      # 규칙 답변 전에 앞 AI 작업이 멈추기를 기다리는 최대 시간(무응답이면 60초에 마감된다)
STOP_POLL_SEC = 0.25
KEEP_SECONDS = 600
MAX_RUNS = 200
INLINE = False  # 테스트 전용 — True면 start()가 워커 스레드 없이 호출 스레드에서 끝까지 실행한다.
STOPPING = {"key": "stopping", "phase": "stopping", "label": "중단하는 중"}


class _Run:
    def __init__(self, base: int = 0) -> None:
        self.base = base   # 이벤트 id 의 시작 — 이어 붙은 실행은 앞 실행이 보낸 id 보다 커야 한다
        self.events: list[tuple[int, str, dict]] = []
        self.cond = threading.Condition()
        self.done = False
        self.cancel = threading.Event()
        self.finished_at = 0.0

    def emit(self, name: str, data: dict) -> None:
        with self.cond:
            self.events.append((self.base + len(self.events) + 1, name, data))
            self.cond.notify_all()

    def finish(self) -> None:
        with self.cond:
            self.done = True
            self.finished_at = time.monotonic()
            self.cond.notify_all()


_RUNS: dict[int, _Run] = {}
_LOCK = threading.Lock()


def _prune() -> None:
    now = time.monotonic()
    for mid in [m for m, r in _RUNS.items() if r.done and now - r.finished_at > KEEP_SECONDS]:
        del _RUNS[mid]
    while len(_RUNS) > MAX_RUNS:
        done = [m for m, r in _RUNS.items() if r.done]
        if not done:
            return
        del _RUNS[done[0]]


def register(assistant_id: int, *, resumed: bool = False) -> _Run | None:
    """메시지의 실행을 등록한다. 이미 돌고 있으면 None."""
    with _LOCK:
        if assistant_id in _RUNS and not _RUNS[assistant_id].done:
            return None
        _prune()
        run = _RUNS[assistant_id] = _Run(int(time.time()) if resumed else 0)
    return run


def launch(target, args: tuple, name: str) -> None:
    if INLINE:
        target(*args)
    else:
        threading.Thread(target=target, args=args, daemon=True, name=name).start()


def source_text(conn: sqlite3.Connection, assistant_id: int) -> tuple[int, str, str | None] | None:
    """assistant 행 → (thread_id, 답해야 할 사용자 질문, chip_id). 재생성이면 부모 체인을 따라 올라간다."""
    db_coach.attach(conn)
    cur = assistant_id
    for _ in range(20):
        row = conn.execute("SELECT thread_id, parent_message_id, role FROM chat_messages WHERE id = ?",
                           (cur,)).fetchone()
        if not row:
            return None
        thread_id, parent, role = row
        if role == "user":
            u = conn.execute("SELECT content, chip_id FROM chat_messages WHERE id = ?", (cur,)).fetchone()
            return thread_id, u[0], u[1]
        if parent is None:
            u = conn.execute("SELECT content, chip_id FROM chat_messages WHERE thread_id = ? AND id < ?"
                             " AND role = 'user' ORDER BY id DESC LIMIT 1", (thread_id, cur)).fetchone()
            return (thread_id, u[0], u[1]) if u else None
        cur = parent
    return None


def wait_stopped(run: _Run, db_file: str, message_id: int) -> None:
    """message_id 의 AI 작업을 중단하고 멈춘 것이 확인될 때까지 기다린다(run 이 중단되면 그만둔다)."""
    cancel(db_file, message_id)
    deadline = time.monotonic() + STOP_WAIT_SEC
    shown = False
    conn = db_coach.connect(db_file)
    try:
        while not run.cancel.is_set() and time.monotonic() < deadline:
            try:
                job = qs.job_for_message(conn, message_id)
                if job is None or job["state"] in qs.TERMINAL:
                    return
                if not shown:
                    shown = True
                    run.emit("stage", dict(STOPPING))
                queue_state.enforce_limits(conn, job["id"])
            except sqlite3.OperationalError:
                pass   # 잠깐의 잠금 — 다음 차례에 다시 본다
            time.sleep(STOP_POLL_SEC)
    finally:
        conn.close()


def _execute(run: _Run, db_file: str, config: dict | None, thread_id: int, assistant_id: int,
             user_text: str, chip_id: str | None, replaces: int | None = None) -> None:
    from src.ai import llm_budget
    conn = sqlite3.connect(db_file)
    try:
        if replaces is not None:
            wait_stopped(run, db_file, replaces)
        with llm_budget.scope(llm_budget.uid_from_db(db_file), "coach"):
            coach_service.generate_reply(conn, thread_id, assistant_id, user_text, config=config,
                                         chip_id=chip_id, on_event=run.emit, cancelled=run.cancel.is_set)
        for name, data in replay_events(conn, assistant_id):
            run.emit(name, data)
    except Exception:
        log.warning("coach 워커 실패 message=%s", assistant_id, exc_info=True)
        run.emit("error", {"status": "error", "reason": "internal", "attempts": []})
    finally:
        conn.close()
        run.finish()


def start(db_file: str | Path, config: dict | None, assistant_id: int, mode: str = "ai", *,
          replaces: int | None = None, resumed: bool = False) -> bool:
    """pending assistant 행의 답변 생성을 시작한다. 이미 돌고 있으면 False.

    mode='rule'이면 AI 호출 없이 규칙 답변만. replaces 는 먼저 멈춰야 하는 앞 답(그 AI 작업이 멈춘 뒤 시작).
    """
    conn = sqlite3.connect(str(db_file))
    try:
        src = source_text(conn, assistant_id)
    finally:
        conn.close()
    if src is None:
        return False
    thread_id, user_text, chip_id = src
    if mode == "rule":   # 이 답만 규칙으로. rule_requested 는 설정에서 AI 를 끈 답과 표시를 구분한다
        ai = {**(config or {}).get("ai", {}), "provider": "rule", "rule_requested": True}
        config = {**(config or {}), "ai": ai}
    run = register(assistant_id, resumed=resumed)
    if run is None:
        return False
    launch(_execute, (run, str(db_file), config, thread_id, assistant_id, user_text, chip_id, replaces),
           f"coach-{assistant_id}")
    return True


def cancel(db_file: str | Path, assistant_id: int, config: dict | None = None) -> str | None:
    """중단을 요청한다. 반환: "stopping"(AI 작업이 멈추기를 기다림) · "cancelled" · 이미 끝난 상태 · None(없는 답).

    처리 중인 AI 작업은 코치 엔진이 멈춘 것이 확인돼야 "중단됨"이 된다(무응답이면 60초에 마감).
    """
    conn = db_coach.connect(db_file)
    try:
        row = conn.execute("SELECT status FROM chat_messages WHERE id = ? AND role = 'assistant'",
                           (assistant_id,)).fetchone()
        if row is None:
            return None
        run = _RUNS.get(assistant_id)
        active = run is not None and not run.done
        if active:
            run.cancel.set()
        job = qs.job_for_message(conn, assistant_id)
        state = qs.request_cancel(conn, job["id"]) if job and job["state"] not in qs.TERMINAL else None
        if active:
            run.emit("stage", dict(STOPPING))
            return "stopping" if state == "running" else "cancelled"
        if row[0] not in coach_service.PENDING_STATUSES:
            return row[0]
        if state != "running":
            conn.execute("UPDATE chat_messages SET status = 'cancelled' WHERE id = ?", (assistant_id,))
            return "cancelled"
    finally:
        conn.close()
    from src.services import coach_resume
    coach_resume.ensure_running(db_file, config, assistant_id)   # 멈춘 것을 확인해 답을 마감할 실행
    return "stopping"


def sse(event_id: int, name: str, data) -> str:
    return f"id: {event_id}\nevent: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


BYE = "event: bye\ndata: {}\n\n"   # id 를 싣지 않는다 — Last-Event-ID 는 그대로


def stream(db_file: str | Path, assistant_id: int, last_event_id: int = 0, ping_seconds: float = PING_SECONDS,
           config: dict | None = None, max_seconds: float = STREAM_MAX_SEC):
    """SSE 문자열 제너레이터. 실행 중이면 실시간으로, 끝났으면 DB 행에서 복원해 보낸다.

    진행 중인데 실행이 없으면(앱이 다시 뜸) 저장된 AI 작업에 다시 붙는다.
    """
    run = _RUNS.get(assistant_id)
    if run is None:
        from src.services import coach_resume
        coach_resume.ensure_running(db_file, config, assistant_id)
        run = _RUNS.get(assistant_id)
    if run is None:
        yield from _stream_stored(db_file, assistant_id, last_event_id)
        return
    idx, opened = 0, time.monotonic()
    while True:
        with run.cond:
            while idx >= len(run.events) and not run.done:
                if not run.cond.wait(timeout=ping_seconds):
                    break
            batch = run.events[idx:]
            finished = run.done and idx + len(batch) >= len(run.events)
        idx += len(batch)
        for eid, name, data in batch:
            if eid > last_event_id:
                yield sse(eid, name, data)
        if finished:
            return
        if time.monotonic() - opened >= max_seconds:
            yield BYE
            return
        if not batch:
            yield ": ping\n\n"


def _stream_stored(db_file: str | Path, assistant_id: int, last_event_id: int):
    conn = sqlite3.connect(str(db_file))
    try:
        view = coach_service.get_message(conn, assistant_id)
        if view is None:
            return
        pending = view["status"] in coach_service.PENDING_STATUSES
        events = [] if pending else replay_events(conn, assistant_id)
    finally:
        conn.close()
    if pending:   # 막 만들어져 아직 실행이 없다 — 잠시 뒤 다시 잇는다
        yield BYE
        return
    if events and last_event_id >= len(events):   # 앞 실행의 id 를 들고 온 화면에도 끝은 알린다
        yield sse(last_event_id + 1, *events[-1])
        return
    for i, (name, data) in enumerate(events, start=1):
        if i > last_event_id:
            yield sse(i, name, data)
