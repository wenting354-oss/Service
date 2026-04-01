from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import numpy as np
from modelscope.pipelines import pipeline
from modelscope.utils.constant import Tasks

from output.base import DummyTTS

logger = logging.getLogger(__name__)


class SambertTTS(DummyTTS):
    """真实 Sambert TTS 实现。

    优先使用 ModelScope 的 Sambert-HiFiGAN pipeline 进行推理。
    若模型未就绪或推理失败，将回退到静音占位输出，避免打断主流程。
    """

    def __init__(self) -> None:
        super().__init__()
        self.tts_pipeline = None

    @property
    def name(self) -> str:
        return "sambert_tts"

    async def start(self, event_bus, config) -> None:
        await super().start(event_bus, config)
        cache_dir = Path(config.tts_cache_dir).expanduser()
        cache_dir.mkdir(parents=True, exist_ok=True)

        try:
            self.tts_pipeline = await asyncio.to_thread(
                pipeline,
                task=Tasks.text_to_speech,
                model=config.tts_model_name,
                model_revision=None,
            )
            logger.info("Sambert 模型加载成功：%s", config.tts_model_name)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Sambert 模型加载失败，将回退占位 TTS：%s", exc)
            self.tts_pipeline = None

    async def synthesize(self, text: str) -> tuple[int, np.ndarray]:
        if not text.strip():
            return await super().synthesize(text)

        if self.tts_pipeline is None:
            logger.warning("Sambert 未可用，当前文本将使用占位静音返回")
            return await super().synthesize(text)

        try:
            result = await asyncio.to_thread(self.tts_pipeline, text)
            sample_rate, audio = self._extract_audio(result)
            if audio.size == 0:
                logger.warning("Sambert 返回空音频，回退占位输出")
                return await super().synthesize(text)
            return sample_rate, audio
        except Exception as exc:  # noqa: BLE001
            logger.exception("Sambert 推理失败，回退占位输出：%s", exc)
            return await super().synthesize(text)

    def _extract_audio(self, result) -> tuple[int, np.ndarray]:
        """兼容 ModelScope 常见返回格式并标准化为 int16 单声道。"""
        sample_rate = int(getattr(self.config, "tts_sample_rate", 16000))

        if isinstance(result, tuple) and len(result) == 2:
            sample_rate = int(result[0])
            return sample_rate, self._to_int16(result[1])

        payload = result
        if isinstance(result, dict):
            for key in ("output_pcm", "pcm", "audio", "wav", "output_wav"):
                if key in result and result[key] is not None:
                    payload = result[key]
                    break
            if "sample_rate" in result:
                sample_rate = int(result["sample_rate"])

        if isinstance(payload, bytes):
            audio = np.frombuffer(payload, dtype=np.int16)
            return sample_rate, audio

        if isinstance(payload, np.ndarray):
            return sample_rate, self._to_int16(payload)

        if isinstance(payload, str):
            path = Path(payload)
            if path.exists():
                try:
                    import soundfile as sf

                    wav, sr = sf.read(path, dtype="float32")
                    return int(sr), self._to_int16(np.asarray(wav))
                except Exception as exc:  # noqa: BLE001
                    logger.exception("读取 Sambert 输出音频文件失败：%s", exc)

        return sample_rate, np.array([], dtype=np.int16)

    @staticmethod
    def _to_int16(audio: np.ndarray) -> np.ndarray:
        if audio.ndim > 1:
            audio = np.mean(audio, axis=1)
        if audio.dtype == np.int16:
            return audio

        audio_f = audio.astype(np.float32)
        peak = float(np.max(np.abs(audio_f))) if audio_f.size else 1.0
        if peak <= 1.0:
            audio_f = audio_f * 32767.0
        return np.clip(audio_f, -32768, 32767).astype(np.int16)
