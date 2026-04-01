from __future__ import annotations

import time

import numpy as np

from core.event_bus import EventBus
from core.types import Event, EventName, Perception
from perception.base import VLPerceptor


class DummyVisionPerceptor(VLPerceptor):
    def __init__(self) -> None:
        self.event_bus: EventBus | None = None
        self._last_energy: float = 0.0

    @property
    def name(self) -> str:
        return "dummy_vision"

    async def start(self, event_bus: EventBus, config) -> None:
        self.event_bus = event_bus
        self.config = config
        self.event_bus.on(EventName.VIDEO_FRAME, self._on_video_frame)

    async def stop(self) -> None:
        if self.event_bus:
            self.event_bus.off(EventName.VIDEO_FRAME, self._on_video_frame)

    async def reload(self, new_config) -> None:
        self.config = new_config

    async def perceive(self, image: np.ndarray, instruction: str = "") -> Perception:
        energy = float(np.mean(np.abs(image.astype(np.float32))))
        moving = abs(energy - self._last_energy) > 2.0
        self._last_energy = energy
        text = f"video frame observed, moving={moving}, energy={energy:.2f}"
        return Perception(
            source=self.name,
            text=text,
            metadata={"moving": moving, "energy": energy, "instruction": instruction, "ts": time.time()},
        )

    async def _on_video_frame(self, event: Event) -> None:
        frame = event.payload.get("frame")
        if frame is None:
            return
        perception = await self.perceive(frame)
        self.event_bus.emit(Event(name=EventName.VL_PERCEPTION, payload=perception))
