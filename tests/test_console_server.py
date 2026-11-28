"""관제 서버 — 라우팅·결정 선택 검증·HTTP 실호출(127.0.0.1 임시 포트)."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from scripts.audit import decisions
from scripts.console import control, deploy, items, server


def _rec(status="open"):
    return {"id": "d1", "kind": "k", "status": status, "options": [{"key": "A", "name": "a", "pros": "", "cons": ""}], "choice": None}


def test_choose_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    p = tmp_path / "d.json"
    decisions.save([_rec()], p)
    assert server.choose("zz", "A", p)["ok"] is False
    assert server.choose("d1", "Z", p)["ok"] is False
    assert server.choose("d1", "A", p)["ok"] is True and decisions.load(p)[0]["status"] == "chosen"
    assert server.choose("d1", "redo", p)["ok"] is True  # chosen 은 변경 가능
    assert server.choose("d1", "A", p)["ok"] is True and decisions.load(p)[0]["status"] == "chosen"  # redo 에서도 재선택 가능


def test_save_note_keeps_status(tmp_path, monkeypatch):
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    p = tmp_path / "d.json"
    decisions.save([_rec()], p)
    assert server.save_note("zz", "x", p)["ok"] is False
    assert server.save_note("d1", "  scope 포함해 재시도  ", p) == {"ok": True, "id": "d1", "text": "scope 포함해 재시도"}
    rec = decisions.load(p)[0]
    assert rec["text"] == "scope 포함해 재시도" and rec["status"] == "open" and not rec.get("choice")
    assert server.save_note("d1", "", p)["text"] == ""


def test_log_tail_and_route(tmp_path):
    p = tmp_path / "progress.log"
    p.write_text("\n".join(str(i) for i in range(200)))
    assert server.log_tail(5, p) == ["195", "196", "197", "198", "199"]
    assert server.route("GET", "/api/nope")[0] == 404
    assert server.route("POST", "/api/control", {"action": "bogus"})[0] == 400


def test_deploy_routes(monkeypatch):
    monkeypatch.setattr(deploy, "candidates", lambda: [{"branch": "feat/x", "ahead": 1, "last_message": "m"}])
    monkeypatch.setattr(deploy, "preview", lambda b: {"branch": b, "stat": "", "commits": [], "ops": False})
    monkeypatch.setattr(deploy, "deploy", lambda b: {"ok": True, "log": []})
    code, body = server.route("GET", "/api/deploy/candidates")
    assert code == 200 and body[0]["branch"] == "feat/x"
    code, body = server.route("GET", "/api/deploy/preview/feat%2Fx")
    assert code == 200 and body["branch"] == "feat%2Fx"  # route 는 디코딩 없이 그대로 넘김(핸들러가 urlparse 만 적용)
    code, body = server.route("POST", "/api/deploy", {"branch": "feat/x"})
    assert code == 200 and body["ok"] is True


def test_http_origin_and_content_type():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        def post(headers):
            req = urllib.request.Request(base + "/api/control", data=json.dumps({"action": "bogus"}).encode(), headers=headers, method="POST")
            try:
                return urllib.request.urlopen(req).status
            except urllib.error.HTTPError as e:
                return e.code
        assert post({"Content-Type": "application/json", "Origin": "http://evil.example"}) == 403
        assert post({"Content-Type": "text/plain"}) == 415
        assert post({"Content-Type": "application/json"}) == 400
    finally:
        srv.shutdown()


def test_static_files_served():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for path, needle in (("/", b"/now.js"), ("/", b'data-a="start"'), ("/", b'id="flags"'), ("/app.js", b"/api/overview"),
                             ("/now.js", b"data-rl"), ("/now.js", "관측".encode()), ("/now.js", b"lastRv"), ("/app.js", b"itHtml"), ("/now.js", b"failedCardHtml"), ("/app.js", b"failedCardHtml"), ("/now.js", b"data-fa"), ("/now.js", "결정함에서 결정".encode()), ("/now.js", "일시중지됨".encode()), ("/now.js", "일시중지 대기 중".encode()), ("/app.js", "'개발','테스트','반영'".encode()), ("/now.js", "실패로 정지".encode()), ("/app.js", "실패로 정지".encode()), ("/console.css", b"details.cfg"), ("/now.js", "반영 실패 — 결정 대기".encode()), ("/app.js", "검토안".encode()), ("/app.js", b"recommend_why"),
                             ("/manifest.webmanifest", b"short_name"), ("/sw.js", b"fetch")):
            body = urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}{path}").read()
            assert needle in body
    finally:
        srv.shutdown()


def test_timers_and_tunable_values(monkeypatch):
    import json as _json
    import subprocess as _sp

    rows = [{"unit": "runpulse-audit.timer", "next": 1_700_000_100_000_000, "last": 1_700_000_000_000_000}]
    def fake(cmd, **k):
        out = "ActiveState=active\nUnitFileState=enabled\nResult=success\nExecMainStatus=0\n" if "show" in cmd else _json.dumps(rows)
        return _sp.CompletedProcess(cmd, 0, stdout=out)
    monkeypatch.setattr(server.subprocess, "run", fake)
    t = server.timers()
    assert t["runpulse-audit"] == {"next": 1_700_000_100, "last": 1_700_000_000, "active": "active", "enabled": "enabled", "result": "success", "exit": "0"}
    assert t["runpulse-watch"]["next"] == 0
    assert set(server.tunable_values()) == set(server.control.TUNABLES)


def test_notify_console_hint(monkeypatch):
    from scripts.autopilot import notify
    monkeypatch.delenv("RUNPULSE_CONSOLE_URL", raising=False)
    assert notify.console_hint() == ""
    monkeypatch.setenv("RUNPULSE_CONSOLE_URL", "https://c.example")
    assert "https://c.example" in notify.console_hint()


def _opt_rec(kind="k", status="chosen"):
    r = _rec(status)
    r.update(kind=kind, choice="A")
    return r


def test_change_choice_from_chosen_and_blocked_kinds(tmp_path, monkeypatch):
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    p = tmp_path / "d.json"
    decisions.save([_opt_rec()], p)
    assert server.choose("d1", "A", p)["ok"] is True
    decisions.save([_opt_rec(kind="vision")], p)
    assert server.choose("d1", "A", p)["ok"] is False


def test_change_choice_applied_reopen_fail(tmp_path, monkeypatch):
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    p = tmp_path / "d.json"
    q = tmp_path / "B.md"
    q.write_text("")
    decisions.save([_opt_rec(status="applied")], p)
    r = server.choose("d1", "A", p, queue_path=q)
    assert r["ok"] is False and decisions.load(p)[0]["status"] == "applied"


def test_review_action(tmp_path, monkeypatch):
    from scripts.autopilot import queue
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    q = tmp_path / "q.md"
    long = "x" * 300
    q.write_text(f'- **[R-1]** {long}\n  <!-- autopilot: {{"stage":"review","mode":"auto","attempts":2,"deps":[]}} -->\n', encoding="utf-8")
    assert server.review_action("R-1", "bad", q)["ok"] is False
    assert server.review_action("R-1", "rework", q)["ok"] is True
    it = queue.parse(q)[0]
    assert (it.stage, it.attempts) == ("queued", 0)
    assert server.review_action("R-1", "done", q)["ok"] is False  # 더는 review 아님
    queue.update_item(q, "R-1", stage="review")
    assert server.review_action("R-1", "done", q)["ok"] is True
    assert queue.parse(q)[0].stage == "done"


def test_failed_action(tmp_path, monkeypatch):
    from scripts.autopilot import queue
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    q = tmp_path / "q.md"
    q.write_text('- **[F-1]** 작업\n  <!-- autopilot: {"stage":"failed","mode":"auto","attempts":2,"deps":[]} -->\n', encoding="utf-8")
    assert server.failed_action("F-1", "bad", "", q)["ok"] is False
    assert server.failed_action("F-1", "requeue", "범위를 줄여라", q)["ok"] is True
    it = queue.parse(q)[0]
    assert (it.stage, it.attempts) == ("queued", 0) and "범위를 줄여라" in it.scope[0]
    assert server.failed_action("F-1", "drop", "", q)["ok"] is False  # 더는 failed 아님
    queue.update_item(q, "F-1", stage="failed")
    assert server.failed_action("F-1", "drop", "", q)["ok"] is True
    it = queue.parse(q)[0]
    assert (it.stage, it.resolution) == ("done", "dropped")


def test_review_text_not_truncated(tmp_path):
    from scripts.console import overview
    q = tmp_path / "q.md"
    q.write_text(f'- **[R-1]** {"y" * 300}\n  <!-- autopilot: {{"stage":"review","mode":"auto","attempts":0,"deps":[]}} -->\n', encoding="utf-8")
    assert len(overview.queue_summary(q)["attention"][0]["text"]) >= 300


def test_pause_action_writes_progress_log(tmp_path):
    r = control.act("pause", state_dir=tmp_path)
    assert r["ok"] and r["pause"]
    assert "일시중지" in (tmp_path / "progress.log").read_text(encoding="utf-8")


def test_pipeline_running_step(tmp_path, monkeypatch):
    from scripts.console import items
    monkeypatch.setattr(items.settings, "STATE_DIR", tmp_path)
    assert items._verify_unit() == ""
    (tmp_path / "verify_state.json").write_text('{"unit": "X-1"}', encoding="utf-8")
    assert items._verify_unit() == "X-1"


def test_timed_verify_marks_and_clears_state(tmp_path, monkeypatch):
    from scripts.autopilot import run_unit
    from scripts.audit import progress
    monkeypatch.setattr(run_unit.settings, "STATE_DIR", tmp_path)
    marks, events = [], []
    monkeypatch.setattr(progress, "mark", lambda m, *a, **k: marks.append(m))
    monkeypatch.setattr(progress, "event", lambda k, **f: events.append((k, f)))
    monkeypatch.setattr(run_unit, "_post_verify", lambda it: (True, ""))
    class It: item_id = "X-1"
    assert run_unit._timed_verify(It()) == (True, "")
    assert events == [("test_start", {"unit": "X-1"})]
    assert any("시작" in m for m in marks) and any("통과" in m for m in marks)
    assert not (tmp_path / "verify_state.json").exists()


def test_deploy_failed_applied_cannot_be_reopened(tmp_path, monkeypatch):
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    p = tmp_path / "d.json"
    decisions.save([_opt_rec(kind="deploy_failed", status="applied")], p)
    assert server.choose("d1", "A", p)["ok"] is False
    decisions.save([_opt_rec(kind="deploy_failed", status="chosen")], p)
    assert server.choose("d1", "A", p)["ok"] is True


def test_choose_promotes_item_immediately(tmp_path, monkeypatch):
    from scripts.autopilot import queue
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    p, q = tmp_path / "d.json", tmp_path / "q.md"
    q.write_text('- **[d1]** 작업\n  <!-- autopilot: {"stage":"failed","mode":"auto","attempts":2,"deps":[]} -->\n', encoding="utf-8")
    rec = _rec()
    rec["options"] = [{"key": "A", "name": "재시도", "pros": "", "cons": "", "action": "retry_exec"}]
    decisions.save([rec], p)
    assert server.choose("d1", "A", p, queue_path=q)["ok"] is True
    assert queue.parse(q)[0].stage == "queued" and decisions.load(p)[0]["status"] == "applied"


def test_failed_action_verify_requeue_carries_diagnosis(tmp_path, monkeypatch):
    from scripts.autopilot import queue
    monkeypatch.setattr(control.settings, "STATE_DIR", tmp_path)
    q = tmp_path / "q.md"
    meta = '{"stage":"failed","mode":"auto","attempts":2,"deps":[],"fail_kind":"verify","fail_reason":"[real] FAILED tests/test_x.py:3 boom","scope":["a.py"]}'
    q.write_text(f"- **[F-1]** 작업\n  <!-- autopilot: {meta} -->\n", encoding="utf-8")
    assert items.item_detail("F-1", q, tmp_path / "d.json", tmp_path, [], [], tmp_path)["item"]["diagnosis"] == {"kind": "real", "target": "tests/test_x.py"}
    assert server.failed_action("F-1", "requeue", "", q)["ok"] is True
    it = queue.parse(q)[0]
    assert "tests/test_x.py" in it.scope and any(s.startswith("이전 실패(real)") for s in it.scope)


def test_queued_action_moves_item_up(tmp_path):
    p = tmp_path / "BACKLOG.md"
    p.write_text("".join(f'- **[{i}]** x\n  <!-- autopilot: {{"stage":"queued","mode":"auto","attempts":0,"deps":[]}} -->\n\n' for i in "AB"), encoding="utf-8")
    assert server.queued_action("B", "top", queue_path=p)["ok"]
    assert [x.item_id for x in server.queue.parse(p)] == ["B", "A"]
    assert not server.queued_action("B", "up", queue_path=p)["ok"]
