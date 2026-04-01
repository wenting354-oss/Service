from __future__ import annotations

from collections import deque
from statistics import median


class LatencyTracker:
    def __init__(self, max_samples: int = 500) -> None:
        self._samples = deque(maxlen=max_samples)

    def add(self, latency_ms: float) -> None:
        self._samples.append(latency_ms)

    def snapshot(self) -> dict[str, float | int]:
        if not self._samples:
            return {"count": 0, "p50": 0.0, "p95": 0.0, "p99": 0.0}
        ordered = sorted(self._samples)
        return {
            "count": len(ordered),
            "p50": float(median(ordered)),
            "p95": float(_percentile(ordered, 95)),
            "p99": float(_percentile(ordered, 99)),
        }


def _percentile(data: list[float], p: int) -> float:
    if not data:
        return 0.0
    idx = min(len(data) - 1, round((p / 100) * (len(data) - 1)))
    return data[idx]
