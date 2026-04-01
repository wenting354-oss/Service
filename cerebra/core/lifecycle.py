from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from core.event_bus import EventBus


class ModuleBase(ABC):
    @abstractmethod
    async def start(self, event_bus: EventBus, config: Any) -> None:
        raise NotImplementedError

    @abstractmethod
    async def stop(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def reload(self, new_config: Any) -> None:
        raise NotImplementedError

    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError
