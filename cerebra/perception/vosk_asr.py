from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import vosk

from core.event_bus import EventBus
from core.lifecycle import ModuleBase
from core.types import Event, EventName, Perception

logger = logging.getLogger(__name__)


class VoskASR(ModuleBase):
    def __init__(self) -> None:
        self.event_bus: EventBus | None = None
        self.recognizer: vosk.KaldiRecognizer | None = None
        self.model: vosk.Model | None = None

    @property
    def name(self) -> str:
        return "vosk_asr"

    async def start(self, event_bus: EventBus, config) -> None:
        self.event_bus = event_bus
        self.config = config
        model_path = Path(config.vosk_model_path).expanduser()
        if not model_path.exists():
            logger.warning("Vosk 模型不存在，请先下载 | model_path=%s", str(model_path))
            return
        self.model = vosk.Model(str(model_path))
        self.recognizer = vosk.KaldiRecognizer(self.model, config.vosk_sample_rate)
        self.event_bus.on(EventName.AUDIO_FRAME, self._on_audio)
        logger.info("Vosk ASR 已启动 | model_path=%s", str(model_path))

    async def stop(self) -> None:
        if self.event_bus:
            self.event_bus.off(EventName.AUDIO_FRAME, self._on_audio)

    async def reload(self, new_config) -> None:
        self.config = new_config

    async def _on_audio(self, event: Event) -> None:
        if not self.recognizer:
            return

        chunk = event.payload.get("audio")
        if chunk is None:
            return

        if isinstance(chunk, np.ndarray):
            audio_bytes = chunk.astype(np.int16).tobytes()
        else:
            audio_bytes = chunk

        accepted = self.recognizer.AcceptWaveform(audio_bytes)
        if accepted:
            result = json.loads(self.recognizer.Result())
            text = (result.get("text") or "").strip()
            if text:
                self.event_bus.emit(
                    Event(name=EventName.ASR_FINAL, payload=Perception(source=self.name, text=text, confidence=1.0))
                )
            return

        partial = json.loads(self.recognizer.PartialResult()).get("partial", "").strip()
        if partial:
            self.event_bus.emit(
                Event(
                    name=EventName.ASR_PARTIAL,
                    payload=Perception(source=self.name, text=partial, confidence=0.5),
                )
            )
