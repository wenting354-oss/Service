from __future__ import annotations

from core.event_bus import EventBus
from core.lifecycle import ModuleBase


class TextOnlyPerceptor(ModuleBase):
    @property
    def name(self) -> str:
        return "text_only_perceptor"

    async def start(self, event_bus: EventBus, config) -> None:
        self.event_bus = event_bus
        self.config = config

    async def stop(self) -> None:
        return

    async def reload(self, new_config) -> None:
        self.config = new_config
