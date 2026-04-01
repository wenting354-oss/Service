import pytest

from cerebellum.text_policy import TextPolicy
from core.types import Context, Perception, ActionType


@pytest.mark.asyncio
async def test_text_policy_question_triggers_brain():
    policy = TextPolicy()
    context = Context(perceptions=[Perception(source="asr", text="这是什么？")])
    action = await policy.act(context)
    assert action.type == ActionType.TOOL_CALL
    assert action.payload["tool"] == "ask_brain"
