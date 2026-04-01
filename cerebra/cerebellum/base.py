from __future__ import annotations

from abc import ABC, abstractmethod

from core.types import Action, Context


class PolicyBase(ABC):
    @abstractmethod
    async def act(self, context: Context) -> Action:
        raise NotImplementedError
