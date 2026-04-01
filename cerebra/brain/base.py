from __future__ import annotations

from abc import ABC, abstractmethod

from core.lifecycle import ModuleBase


class BrainBase(ModuleBase, ABC):
    @abstractmethod
    async def think(self, query: str) -> str:
        raise NotImplementedError
