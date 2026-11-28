"""scripts/autopilot/prompts.py — 배치 프롬프트·배치 예산 스케일링.

크기 1 배치는 기존 build_prompt 와 바이트 단위로 같아야 한다(하위호환 불변식).
"""
import pytest

from scripts.autopilot import prompts, queue


def _code(iid, scope=("x.py",), verify=("true",)):
    return queue.QueueItem(item_id=iid, text=f"설명 {iid}", kind="code",
                           scope=list(scope), verify=list(verify))


def test_single_item_batch_equals_build_prompt():
    item = _code("AUD-1")
    assert prompts.build_batch_prompt([item]) == prompts.build_prompt(item)


def test_batch_prompt_lists_items_in_order_with_ids():
    prompt = prompts.build_batch_prompt([_code("AUD-1"), _code("AUD-2")])
    assert "작업 목록 (2건" in prompt
    assert prompt.index("[AUD-1]") < prompt.index("[AUD-2]")


def test_batch_prompt_contains_required_instructions():
    prompt = prompts.build_batch_prompt([_code("AUD-1"), _code("AUD-2")])
    assert "작업 N 을 커밋하기 전에는 작업 N+1 을 시작하지 마세요" in prompt
    assert "type: <항목ID> — 설명" in prompt
    assert "BACKLOG.md 의 어떤 항목" in prompt
    assert "-C" in prompt and "옵션 없이" in prompt


def test_batch_prompt_embeds_per_item_scope_and_verify():
    a = _code("AUD-1", scope=("hub.py",), verify=("pytest a",))
    b = _code("AUD-2", scope=("hub.py", "b.py"), verify=())
    prompt = prompts.build_batch_prompt([a, b])
    assert "pytest a" in prompt
    assert "b.py" in prompt
    assert prompts.fail_handling.DEFAULT_VERIFY in prompt


def test_batch_rejects_docs_items():
    docs = queue.QueueItem(item_id="D-1", text="문서", kind="docs")
    with pytest.raises(ValueError):
        prompts.build_batch_prompt([_code("AUD-1"), docs])


def test_build_cmd_default_budget_unchanged():
    from scripts.autopilot import settings
    joined = " ".join(prompts.build_cmd("p", "code"))
    assert f"--max-budget-usd {settings.PER_RUN_MAX_USD_CODE}" in joined


def test_build_cmd_budget_scales_with_batch_size():
    from scripts.autopilot import settings
    joined = " ".join(prompts.build_cmd("p", "code", 3))
    assert f"--max-budget-usd {settings.PER_RUN_MAX_USD_CODE * 3}" in joined
