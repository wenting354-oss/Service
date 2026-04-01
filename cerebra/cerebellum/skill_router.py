from __future__ import annotations

import time

from cerebellum.text_policy import TextPolicy
from core.event_bus import EventBus
from core.lifecycle import ModuleBase
from core.types import Action, Context, Event, EventName, BrainOutput, Perception


class SkillRouter(ModuleBase):
    """小脑技能路由器。

    负责把感知结果组装为统一 Context，调用当前策略，产出 Action。
    """

    def __init__(self) -> None:
        self.event_bus: EventBus | None = None
        self.policy = TextPolicy()
        self.pending_brain_output: BrainOutput | None = None

    @property
    def name(self) -> str:
        return "skill_router"

    async def start(self, event_bus: EventBus, config) -> None:
        self.event_bus = event_bus
        self.config = config
        self.event_bus.on(EventName.ASR_FINAL, self._on_perception)
        self.event_bus.on(EventName.VL_PERCEPTION, self._on_perception)
        self.event_bus.on(EventName.BRAIN_OUTPUT, self._on_brain_output)

    async def stop(self) -> None:
        if self.event_bus:
            self.event_bus.off(EventName.ASR_FINAL, self._on_perception)
            self.event_bus.off(EventName.VL_PERCEPTION, self._on_perception)
            self.event_bus.off(EventName.BRAIN_OUTPUT, self._on_brain_output)

    async def reload(self, new_config) -> None:
        self.config = new_config

    async def _on_brain_output(self, event: Event) -> None:
        # 慢环结果不会立即打断本轮，而是注入下一次感知循环。
        self.pending_brain_output = event.payload

    async def _on_perception(self, event: Event) -> None:
        perception: Perception = event.payload
        context = Context(perceptions=[perception])
        if self.pending_brain_output:
            # 将上一个慢环结果作为脑指令注入当前上下文。
            context = Context(perceptions=[perception], brain_instruction=self.pending_brain_output.instruction)
            self.pending_brain_output = None

        start = time.perf_counter()
        action = await self.policy.act(context)
        elapsed = (time.perf_counter() - start) * 1000
        action_with_latency = Action(
            type=action.type,
            payload=action.payload,
            metadata=action.metadata,
            latency_ms=elapsed,
        )
        self.event_bus.emit(Event(name=EventName.ACTION_READY, payload=action_with_latency))
