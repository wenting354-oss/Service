from __future__ import annotations

import numpy as np


def to_int16_mono(audio: np.ndarray) -> np.ndarray:
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)
    if audio.dtype != np.int16:
        audio = np.clip(audio, -32768, 32767).astype(np.int16)
    return audio


def resample_linear(audio: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    if src_rate == dst_rate or len(audio) == 0:
        return audio
    ratio = dst_rate / src_rate
    dst_len = int(len(audio) * ratio)
    src_idx = np.arange(len(audio))
    dst_idx = np.linspace(0, len(audio) - 1, dst_len)
    return np.interp(dst_idx, src_idx, audio).astype(np.int16)
