from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from core.lifecycle import ModuleBase
from core.types import Perception


class VLPerceptor(ModuleBase, ABC):
    @abstractmethod
    async def perceive(self, image: np.ndarray, instruction: str = "") -> Perception:
        raise NotImplementedError
