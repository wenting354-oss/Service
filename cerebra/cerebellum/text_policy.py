from __future__ import annotations

from cerebellum.base import PolicyBase
from core.types import Action, ActionType, Context


class TextPolicy(PolicyBase):
    """默认规则策略。

    该策略用于 Demo 快速闭环：
    - 问候语直接回复
    - 疑问句触发慢环脑模块
    - 其余场景回显
    """

    async def act(self, context: Context) -> Action:
        texts = [p.text.strip() for p in context.perceptions if p.text and p.text.strip()]
        if not texts:
            # 无有效文本时保持静默，避免无意义播报。
            return Action(type=ActionType.SILENCE, payload=None)

        if context.brain_instruction:
            # 若慢环已产出指令，则优先执行脑回注结果。
            return Action(type=ActionType.TEXT_REPLY, payload=context.brain_instruction)

        user_input = " ".join(texts)
        if any(g in user_input.lower() for g in ["你好", "嗨", "hello", "hi"]):
            return Action(type=ActionType.TEXT_REPLY, payload="你好，我是 TrashCerebra 助手。")

        if any(q in user_input for q in ["？", "?", "什么", "怎么", "为什么", "多少"]):
            return Action(type=ActionType.TOOL_CALL, payload={"tool": "ask_brain", "query": user_input})

        return Action(type=ActionType.TEXT_REPLY, payload=f"你说的是：{user_input}")
