"""무인 claude -p 격리 — 개인 설정·플러그인·외부 연결(MCP·claude.ai 커넥터)·자동 메모리를 싣지 않는다."""
from __future__ import annotations

import os

# user(개인 설정·플러그인)와 local(worktree 가 메인 체크아웃 것을 쓰는 허용 규칙)은 읽지 않는다.
# CLAUDE.md·.claude/rules 같은 git 추적 지침은 project 소스로 그대로 읽힌다.
BASE_ARGS = ("--setting-sources", "project", "--strict-mcp-config")
UNIT_TOOLS = "Bash,Read,Write,Edit,Grep,Glob"
ENV_OVERRIDES = {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "ENABLE_CLAUDEAI_MCP_SERVERS": "false"}


def args(tools: str) -> list[str]:
    """격리 인자. tools 는 세션에 존재할 내장 도구 목록(빈 문자열이면 도구 없음)."""
    return [*BASE_ARGS, "--tools", tools]


def env(base: dict | None = None) -> dict:
    return {**(os.environ if base is None else base), **ENV_OVERRIDES}
