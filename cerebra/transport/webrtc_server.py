from __future__ import annotations

from collections import deque
import logging

import numpy as np

from core.event_bus import EventBus
from core.types import Event, EventName
from transport.audio_utils import resample_linear, to_int16_mono

logger = logging.getLogger(__name__)


class WebRTCServer:
    def __init__(self, event_bus: EventBus, target_rate: int = 16000) -> None:
        self.event_bus = event_bus
        self.target_rate = target_rate
        self.tts_queue: deque[tuple[int, np.ndarray]] = deque(maxlen=64)
        self.event_bus.on(EventName.TTS_AUDIO_READY, self._on_tts_audio)

    async def _on_tts_audio(self, event: Event) -> None:
        sr = int(event.payload.get("sample_rate", self.target_rate))
        audio = event.payload.get("audio")
        if isinstance(audio, np.ndarray):
            self.tts_queue.append((sr, audio))

    async def process_audio(self, audio: tuple[int, np.ndarray]):
        sample_rate, chunk = audio
        mono = to_int16_mono(chunk)
        chunk_16k = resample_linear(mono, sample_rate, self.target_rate)
        self.event_bus.emit(Event(name=EventName.AUDIO_FRAME, payload={"sample_rate": self.target_rate, "audio": chunk_16k}))

        if self.tts_queue:
            return self.tts_queue.popleft()
        return self.target_rate, np.zeros_like(chunk_16k)

    async def process_video(self, frame: np.ndarray) -> None:
        self.event_bus.emit(Event(name=EventName.VIDEO_FRAME, payload={"frame": frame}))

    def build_app(self) -> dict:
        # Keep a plain interface so FastRTC can be integrated without blocking local tests.
        return {
            "host": "0.0.0.0",
            "port": 8765,
            "message": "FastRTC integration point ready",
        }
