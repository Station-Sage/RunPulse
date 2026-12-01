"""v48 — Claude CLI 큐(V2-AI-CLAUDE-QUEUE)의 AI 작업 종류·상태 값.

표 정의는 `db_coach_schema` 에 있다(v53 부터 coach.db, ADR-085).
"""
from __future__ import annotations

AI_JOB_KINDS = ("coach", "insight_polish", "narrative", "adherence", "plan_draft", "deep_analysis", "ping")
AI_JOB_STATES = ("queued", "running", "done", "failed", "cancelled", "expired")
