from __future__ import annotations

import numpy as np

from core.event_bus import EventBus
from core.lifecycle import ModuleBase
from core.types import Event, EventName


class OutputBase(ModuleBase):
    async def synthesize(self, text: str) -> tuple[int, np.ndarray]:
        raise NotImplementedError


class DummyTTS(OutputBase):
    def __init__(self) -> None:
        self.event_bus: EventBus | None = None

    @property
    def name(self) -> str:
        return "dummy_tts"

    async def start(self, event_bus: EventBus, config) -> None:
        self.event_bus = event_bus
        self.config = config
        self.event_bus.on(EventName.TTS_REQUEST, self._on_tts_request)

    async def stop(self) -> None:
        if self.event_bus:
            self.event_bus.off(EventName.TTS_REQUEST, self._on_tts_request)

    async def reload(self, new_config) -> None:
        self.config = new_config

    async def synthesize(self, text: str) -> tuple[int, np.ndarray]:
        duration_s = min(1.2, max(0.2, len(text) * 0.03))
        sample_rate = self.config.tts_sample_rate
        length = int(duration_s * sample_rate)
        silence = np.zeros(length, dtype=np.int16)
        return sample_rate, silence

    async def _on_tts_request(self, event: Event) -> None:
        text = event.payload.get("text", "")
        sample_rate, audio = await self.synthesize(text)
        self.event_bus.emit(
            Event(
                name=EventName.TTS_AUDIO_READY,
                payload={"sample_rate": sample_rate, "audio": audio, "text": text},
            )
        )
