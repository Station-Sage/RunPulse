"""job 실행 중 DB 와 주고받기 — 진행 기록·취소 확인은 답을 끊지 않고, 결과 저장은 DB 가 풀릴 때까지 다시 한다 (ADR-084)."""
from __future__ import annotations

import json
import sqlite3
import time

from src import db_coach
from src.ai_worker import queue_store as qs

PROGRESS_BUSY_SEC = 0.2         # 진행 기록·취소 확인은 잠금을 기다리지 않는다(다음 차례에 다시)
SAVE_RETRY_LIMIT_SEC = 900.0    # 결과 저장은 이 시간까지 다시 시도한다
SAVE_RETRY_PAUSE_SEC = 1.0


def retry_locked(fn, *, limit_sec: float | None = None, pause_sec: float | None = None,
                 sleep=time.sleep, clock=time.monotonic):
    """DB 가 잠겨 있으면 풀릴 때까지 fn 을 다시 부른다. 다른 오류와 한도 초과는 그대로 올린다."""
    limit = SAVE_RETRY_LIMIT_SEC if limit_sec is None else limit_sec
    pause = SAVE_RETRY_PAUSE_SEC if pause_sec is None else pause_sec
    start = clock()
    while True:
        try:
            return fn()
        except sqlite3.OperationalError as e:
            msg = str(e).lower()
            if ("locked" not in msg and "busy" not in msg) or clock() - start >= limit:
                raise
            sleep(pause)


class Reporter:
    """한 job 의 진행 기록·취소 확인(짧게 기다리는 별도 연결). DB 오류는 턴에 올리지 않는다."""

    def __init__(self, db_path, job_id: int):
        self.job_id = job_id
        self.conn = db_coach.connect(db_path, timeout=PROGRESS_BUSY_SEC)

    def cancelled(self) -> bool:
        try:
            return qs.cancel_requested(self.conn, self.job_id)
        except sqlite3.Error:
            return False

    def progress(self, res) -> None:
        """조회한 도구·하는 일·받은 이벤트 수를 남긴다 — 이벤트가 오면 "소식"(progress_at)이 새로워진다."""
        try:
            state = {"tools": res.tool_names, "phase": res.last_activity, "events": res.events}
            qs.update_progress(self.conn, self.job_id, json.dumps(state), res.partial_text)
        except sqlite3.Error:
            pass

    def close(self) -> None:
        self.conn.close()
