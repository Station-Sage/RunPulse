"""session_pool 테스트용 가짜 claude CLI — stream-json 다중 턴·interrupt 흉내."""
import json
import select
import sys
import time

sid = sys.argv[sys.argv.index("--session-id") + 1] if "--session-id" in sys.argv else (
    sys.argv[sys.argv.index("--resume") + 1] if "--resume" in sys.argv else "none")
if "--resume" in sys.argv and "BADRESUME" in " ".join(sys.argv):
    sys.exit(1)
if "--resume" in sys.argv and ("MISSINGSESSION" in sys.argv or "EXECERROR" in sys.argv):
    # 실제 CLI(2.1.332) 모양 — 첫 입력 뒤 error_during_execution 결과를 내고 끝난다.
    sys.stdin.readline()
    why = f"No conversation found with session ID: {sid}" if "MISSINGSESSION" in sys.argv else "API Error"
    print(json.dumps({"type": "result", "subtype": "error_during_execution", "is_error": True,
                      "session_id": sid, "errors": [why], "usage": {}}), flush=True)
    sys.exit(1)
turn = 0


def out(o):
    sys.stdout.write(json.dumps(o) + "\n")
    sys.stdout.flush()


out({"type": "system", "subtype": "init", "session_id": sid})
for line in sys.stdin:
    m = json.loads(line)
    if m.get("type") == "control_request":
        continue
    text = m["message"]["content"]
    ask = text.split("## 사용자 질문")[-1]   # 흉내 낼 동작은 이번 질문에서만 고른다(앞에 이전 대화가 붙는다)
    turn += 1
    if "SLOW" in ask:
        t0 = time.time()
        while time.time() - t0 < 30:
            if select.select([sys.stdin], [], [], 0.05)[0]:
                if json.loads(sys.stdin.readline()).get("type") == "control_request":
                    out({"type": "result", "subtype": "success", "session_id": sid, "result": None, "usage": {}})
                    break
        continue
    if "HOLDTOOL" in ask:   # 조회를 알린 뒤 한동안 아무것도 내지 않는다
        out({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "mcp__runpulse__get_wellness"}]}})
        time.sleep(4)
    if "DEAF" in ask:   # interrupt 를 무시하고 답도 늦게 낸다
        time.sleep(30)
    for _ in range(8 if "STREAM" in ask else 0):
        out({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "s"}}})
        time.sleep(0.25)
    for _ in range(3 if "TOOLS" in ask else 0):
        out({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "x"}]}})
    out({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "a"}}})
    done = {"type": "result", "subtype": "success", "session_id": sid, "result": f"turn{turn}:{text[:20]}",
            "usage": {"input_tokens": 10, "output_tokens": 5}}
    if "GLUE" in ask:   # 결과와 같은 덩어리로 뒤따르는 줄 (한도 알림, 남는 결과)
        after = [{"type": "rate_limit_event", "rate_limit_info": {"status": "rejected"}},
                 {"type": "result", "subtype": "success", "session_id": sid, "result": "leftover", "usage": {}}]
        sys.stdout.write("".join(json.dumps(o) + "\n" for o in [done, *after]))
        sys.stdout.flush()
        continue
    out(done)
    if "TAIL" in ask:   # 턴이 끝난 뒤 남는 출력
        time.sleep(0.3)
        out({"type": "result", "subtype": "success", "session_id": sid, "result": "leftover", "usage": {}})
