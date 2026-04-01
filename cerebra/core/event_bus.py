from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable

from core.types import Event, EventName

logger = logging.getLogger(__name__)

Handler = Callable[[Event], Awaitable[None]]


class EventBus:
    """单进程异步事件总线。

    设计目标：
    1. 用最少依赖完成模块解耦。
    2. 任意 handler 失败不影响主循环。
    3. 可通过 debug 模式观察每个 handler 的耗时。
    """

    def __init__(self, debug: bool = False):
        self._handlers: dict[EventName, list[Handler]] = defaultdict(list)
        self._queue: asyncio.Queue[Event] = asyncio.Queue()
        self._running = False
        self._debug = debug
        self._emitted_total = 0
        self._processed_total = 0
        self._error_total = 0

    def on(self, event_name: EventName, handler: Handler) -> None:
        """注册事件处理器。"""
        self._handlers[event_name].append(handler)

    def off(self, event_name: EventName, handler: Handler) -> None:
        """注销事件处理器。"""
        if handler in self._handlers.get(event_name, []):
            self._handlers[event_name].remove(handler)

    def emit(self, event: Event) -> None:
        """非阻塞投递事件。"""
        self._emitted_total += 1
        self._queue.put_nowait(event)

    async def start(self) -> None:
        """启动事件分发循环。"""
        self._running = True
        logger.info("事件总线启动 | debug=%s", self._debug)
        while self._running:
            event = await self._queue.get()
            handlers = list(self._handlers.get(event.name, []))
            if self._debug:
                logger.info("事件到达 | name=%s | handlers=%s", event.name.value, len(handlers))
            for handler in handlers:
                # 逐个 handler 调用，避免一个 handler 饥饿占满总线。
                start = time.perf_counter()
                try:
                    await handler(event)
                except Exception as exc:  # noqa: BLE001
                    # 出错仅记录，不中断总线。
                    self._error_total += 1
                    logger.exception(
                        "event_handler_error",
                        extra={
                            "event_name": event.name.value,
                            "handler": getattr(handler, "__name__", str(handler)),
                            "error": str(exc),
                        },
                    )
                finally:
                    self._processed_total += 1
                    if self._debug:
                        elapsed_ms = (time.perf_counter() - start) * 1000
                        logger.info(
                            "处理器耗时 | event=%s | handler=%s | elapsed_ms=%.3f",
                            event.name.value,
                            getattr(handler, "__name__", str(handler)),
                            round(elapsed_ms, 3),
                        )

    async def stop(self) -> None:
        """请求停止总线并通过占位事件唤醒 queue。"""
        self._running = False
        # Push a noop event to unblock queue wait if needed.
        self.emit(Event(name=EventName.ERROR, payload={"message": "shutdown"}))
        logger.info("事件总线已停止")

    def snapshot(self) -> dict[str, object]:
        """返回总线运行快照，用于监控 API。"""
        return {
            "running": self._running,
            "queue_size": self._queue.qsize(),
            "handlers": {k.value: len(v) for k, v in self._handlers.items()},
            "emitted_total": self._emitted_total,
            "processed_total": self._processed_total,
            "error_total": self._error_total,
        }
