"""무인 claude -p 격리(scripts/autopilot/isolation.py) — 개인 설정·외부 연결·자동 메모리를 싣지 않는다."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

from scripts.audit import agents, inventory, known
from scripts.autopilot import isolation, prompts, settings, stream


def _value(cmd: list[str], flag: str) -> str:
    return cmd[cmd.index(flag) + 1]


def test_unit_command_is_isolated():
    cmd = prompts.build_cmd("p", "code")
    assert _value(cmd, "--setting-sources") == "project"
    assert "--strict-mcp-config" in cmd
    assert _value(cmd, "--tools") == isolation.UNIT_TOOLS


def test_audit_command_is_isolated(monkeypatch):
    seen: list[list[str]] = []
    monkeypatch.setattr(agents.pacing, "check", lambda: SimpleNamespace(allowed=True))
    monkeypatch.setattr(agents.stream, "run", lambda cmd, *a, **k: seen.append(cmd) or ("", 0, False))
    monkeypatch.setattr(agents.ledger, "append", lambda entry: None)
    agents.ask("p", "haiku")
    agents.ask("p", "haiku", "Read,Grep,Glob")
    assert [_value(c, "--tools") for c in seen] == ["", "Read,Grep,Glob"]
    assert all(_value(c, "--setting-sources") == "project" and "--strict-mcp-config" in c for c in seen)


def test_env_disables_memory_and_connectors():
    env = isolation.env({"HOME": "/h"})
    assert env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"
    assert env["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"
    assert env["HOME"] == "/h"


def test_stream_run_passes_isolated_env(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "LEDGER_PATH", tmp_path / "ledger.jsonl")
    code = "import os; print(os.environ['CLAUDE_CODE_DISABLE_AUTO_MEMORY'])"
    out, rc, _ = stream.run([sys.executable, "-c", code], 10)
    assert rc == 0 and out.strip() == "1"


def test_tests_never_touch_live_state():
    host = Path(os.environ["RUNPULSE_AUTOPILOT_HOST"])
    assert host.name.startswith("rp-test-host-")
    for path in (settings.STOP_PATH, settings.QUEUE_PATH, known.KNOWN_PATH, inventory.LEDGER_PATH):
        assert path.is_relative_to(host)
