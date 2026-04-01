from __future__ import annotations

from collections.abc import Awaitable, Callable

from core.event_bus import EventBus
from core.lifecycle import ModuleBase
from core.types import Action, ActionType, Event, EventName


class ToolExecutor(ModuleBase):
    def __init__(self) -> None:
        self.event_bus: EventBus | None = None
        self.tools: dict[str, Callable[[dict], Awaitable[None]]] = {}

    @property
    def name(self) -> str:
        return "tool_executor"

    async def start(self, event_bus: EventBus, config) -> None:
        self.event_bus = event_bus
        self.config = config
        self.tools = {"ask_brain": self._ask_brain}
        self.event_bus.on(EventName.ACTION_READY, self._on_action)

    async def stop(self) -> None:
        if self.event_bus:
            self.event_bus.off(EventName.ACTION_READY, self._on_action)

    async def reload(self, new_config) -> None:
        self.config = new_config

    async def _on_action(self, event: Event) -> None:
        action: Action = event.payload
        if action.type != ActionType.TOOL_CALL:
            if action.type == ActionType.TEXT_REPLY:
                self.event_bus.emit(Event(name=EventName.TTS_REQUEST, payload={"text": action.payload}))
            return

        tool_name = action.payload.get("tool")
        fn = self.tools.get(tool_name)
        if fn:
            await fn(action.payload)

    async def _ask_brain(self, params: dict) -> None:
        self.event_bus.emit(Event(name=EventName.BRAIN_TRIGGERED, payload=params))
