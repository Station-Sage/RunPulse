"""Claude CLI 실행기 — argv 조립, stream-json 파싱, 쿼터 감지, 서브프로세스 구동 (flask 의존 없음)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Mapping

QUOTA_PAUSE_FALLBACK_SEC = 15 * 60
# CLI 에 넘기는 환경 변수 — PATH·HOME 밖에는 이 이름만(컨테이너의 프록시 설정). 그 밖의 값은 넘기지 않는다.
CLI_ENV_PASS = ("HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "DISABLE_AUTOUPDATER")
TOKEN_FILE_ENV = "CQ_TOKEN_FILE"
_SESSION_MISSING = "No conversation found"
_QUOTA_WORDS = re.compile(r"usage limit|rate limit|limit reached|quota|too many requests|overloaded_quota", re.I)


def build_argv(*, model: str, system_prompt_file: str | None = None, mcp_config: str | None = None,
               allowed_tools: list[str] | None = None, session_id: str | None = None,
               resume: bool = False, persist: bool = False, streaming_input: bool = False,
               partial: bool = False, claude_bin: str = "claude") -> list[str]:
    """격리 플래그를 고정한 `claude -p` argv. 프롬프트는 stdin 으로 전달한다."""
    argv = [claude_bin, "-p", "--model", model]
    if system_prompt_file:
        argv += ["--system-prompt-file", system_prompt_file]
    argv += ["--tools", "", "--setting-sources", "", "--disable-slash-commands"]
    if mcp_config:
        argv += ["--strict-mcp-config", "--mcp-config", mcp_config]
        if allowed_tools:
            argv += ["--allowedTools", ",".join(allowed_tools)]
    else:
        argv += ["--strict-mcp-config"]
    argv += ["--output-format", "stream-json", "--verbose"]
    if streaming_input:
        argv += ["--input-format", "stream-json"]
    if partial:
        argv += ["--include-partial-messages"]
    if persist and session_id:
        argv += ["--resume", session_id] if resume else ["--session-id", session_id]
    else:
        argv += ["--no-session-persistence"]
    return argv


def read_token(path: str) -> str:
    """토큰 파일의 값(공백·줄바꿈 제거). 읽을 수 없으면 빈 문자열."""
    try:
        return "".join(Path(path).read_text(encoding="utf-8").split())
    except (OSError, UnicodeDecodeError):
        return ""


def cli_env(source: Mapping[str, str] | None = None) -> dict:
    """CLI 에 넘기는 환경. `CQ_TOKEN_FILE` 이 있으면 그 파일의 토큰을 CLI 환경에만 넣는다."""
    src = os.environ if source is None else source
    env = {"PATH": src.get("PATH", "/usr/bin:/bin"), "HOME": str(Path.home())}
    env.update({k: src[k] for k in CLI_ENV_PASS if k in src})
    token = read_token(src[TOKEN_FILE_ENV]) if src.get(TOKEN_FILE_ENV) else ""
    if token:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    return env


def build_mcp_config(*, user_id: str, pythonpath: str, python_bin: str | None = None,
                     path_env: str = "/usr/bin:/bin", home: str = "") -> dict:
    """runpulse MCP 서버 한 개만 담은 설정. 사용자 id 는 환경변수로 고정된다.

    python_bin 기본값은 워커를 실행 중인 인터프리터다(호스트와 컨테이너의 설치 위치가 다르다).
    """
    return {"mcpServers": {"runpulse": {
        "command": python_bin or sys.executable, "args": ["-m", "src.mcp_server"],
        "env": {"PYTHONPATH": pythonpath, "RUNPULSE_USER_ID": user_id, "PATH": path_env, "HOME": home},
    }}}


@dataclass
class RunResult:
    text: str = ""
    session_id: str | None = None
    is_error: bool = False
    error_reason: str | None = None
    quota: bool = False
    quota_reset_at: str | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    cache_read: int = 0
    tool_calls: int = 0
    tool_names: list = field(default_factory=list)
    partial_text: str = ""
    last_activity: str = ""   # 마지막으로 하던 일 "tool"(조회) | "text"(답 쓰기)
    got_result: bool = False
    session_missing: bool = False  # --resume 한 세션을 CLI 가 찾지 못함
    events: int = 0
    extra: dict = field(default_factory=dict)


def parse_line(line: str) -> dict | None:
    line = line.strip()
    if not line.startswith("{"):
        return None
    try:
        d = json.loads(line)
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def _reset_iso(resets_at) -> str | None:
    if isinstance(resets_at, (int, float)) and resets_at > 0:
        return datetime.fromtimestamp(resets_at, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return None


def fallback_pause_until(now: datetime | None = None) -> str:
    n = now or datetime.now(timezone.utc)
    return (n + timedelta(seconds=QUOTA_PAUSE_FALLBACK_SEC)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def feed(res: RunResult, ev: dict) -> None:
    """이벤트 하나를 누적 결과에 반영한다."""
    res.events += 1
    t = ev.get("type")
    if t == "system" and ev.get("subtype") == "init":
        res.session_id = ev.get("session_id") or res.session_id
    elif t == "stream_event":
        e = ev.get("event") or {}
        d = e.get("delta") or {}
        if e.get("type") == "content_block_delta" and d.get("type") == "text_delta":
            res.partial_text += d.get("text", "")
            res.last_activity = "text"
    elif t == "assistant":
        for b in (ev.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                res.tool_calls += 1
                res.tool_names.append(str(b.get("name", "")).removeprefix("mcp__runpulse__"))
                res.last_activity = "tool"
    elif t == "rate_limit_event":
        info = ev.get("rate_limit_info") or {}
        if info.get("status") not in (None, "allowed", "allowed_warning"):
            res.quota = True
            res.quota_reset_at = _reset_iso(info.get("resetsAt"))
    elif t == "result":
        res.got_result = True
        res.session_id = ev.get("session_id") or res.session_id
        u = ev.get("usage") or {}
        res.tokens_in = int(u.get("input_tokens", 0)) + int(u.get("cache_creation_input_tokens", 0))
        res.tokens_out = int(u.get("output_tokens", 0))
        res.cache_read = int(u.get("cache_read_input_tokens", 0))
        res.text = ev.get("result") or res.partial_text
        if ev.get("is_error") or ev.get("subtype") not in (None, "success"):
            res.is_error = True
            res.error_reason = str(ev.get("subtype") or "cli_error")
            if any(str(e).startswith(_SESSION_MISSING) for e in ev.get("errors") or []):
                res.session_missing = True
            if _QUOTA_WORDS.search(res.text or "") or ev.get("api_error_status") == 429:
                res.quota = True


def run(argv: list[str], *, prompt: str, cwd: str, env: dict | None, deadline_sec: float,
        should_cancel: Callable[[], bool] | None = None,
        on_progress: Callable[[RunResult], None] | None = None,
        progress_every_sec: float = 1.0) -> RunResult:
    """CLI 를 실행해 stream-json 을 소비한다. 마감·취소·예외 시 프로세스를 종료한다."""
    res = RunResult()
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            cwd=cwd, env=env, text=True, bufsize=1)
    try:
        proc.stdin.write(prompt)
        proc.stdin.close()
    except OSError:
        pass
    start = last = time.monotonic()
    told = 0   # 마지막으로 알린 때의 이벤트 수
    import selectors
    sel = selectors.DefaultSelector()
    sel.register(proc.stdout, selectors.EVENT_READ)
    reason = None
    finished = False
    try:
        while True:
            now = time.monotonic()
            if now - start > deadline_sec:
                reason = "deadline"
            elif should_cancel and should_cancel():
                reason = "cancelled"
            if reason:
                proc.kill()
                break
            if sel.select(timeout=0.5):
                line = proc.stdout.readline()
                if not line:
                    break
                ev = parse_line(line)
                if ev:
                    feed(res, ev)
            elif proc.poll() is not None:
                break
            # 새 출력이 있으면 간격을 두고 알린다 — 뒤에 아무것도 안 와도 마지막 상태가 남는다
            if on_progress and res.events != told and time.monotonic() - last >= progress_every_sec:
                last, told = time.monotonic(), res.events
                on_progress(res)
        finished = True
    finally:
        sel.close()
        if not finished:   # 콜백 예외로 빠져나가면 CLI 를 남기지 않는다
            proc.kill()
            proc.wait()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    if reason:
        res.is_error, res.error_reason = True, reason
    elif not res.got_result:
        res.is_error, res.error_reason = True, f"no_result_rc{proc.returncode}"
    return res
