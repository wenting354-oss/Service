from __future__ import annotations

import asyncio
import logging
from contextlib import suppress

from api.server import APIServer

from config.settings import Settings
from core.event_bus import EventBus
from core.registry import ModuleRegistry

from brain.llm_brain import LLMBrain
from cerebellum.skill_router import SkillRouter
from cerebellum.tool_executor import ToolExecutor
from output.base import DummyTTS
from output.sambert_tts import SambertTTS
from perception.dummy_vision import DummyVisionPerceptor
from perception.vosk_asr import VoskASR
from utils.logging_config import setup_logging


logger = logging.getLogger(__name__)


def configure_logging(level: str) -> None:
    """兼容旧签名，内部转调标准 logging 配置。"""
    setup_logging(level=level, fmt="text")
    logger.info("日志系统配置完成")


async def run() -> None:
    """启动系统主循环。

    流程说明：
    1. 读取配置并初始化日志。
    2. 启动事件总线。
    3. 按角色注册并启动模块。
    4. 进入常驻循环，直到收到退出信号。
    """

    settings = Settings()
    setup_logging(level=settings.log_level, fmt=settings.log_format)

    event_bus = EventBus(debug=settings.app_env != "prod")
    registry = ModuleRegistry()

    registry.register("asr", VoskASR)
    registry.register("vl_perceptor", DummyVisionPerceptor)
    registry.register("policy", SkillRouter)
    registry.register("tool_executor", ToolExecutor)
    registry.register("brain", LLMBrain)
    if str(settings.tts_provider).lower() == "sambert":
        registry.register("tts", SambertTTS)
    else:
        registry.register("tts", DummyTTS)

    bus_task = asyncio.create_task(event_bus.start())
    api_server = APIServer(settings=settings, event_bus=event_bus, registry=registry)
    api_task = asyncio.create_task(api_server.start())

    await registry.start_role("asr", event_bus, settings)
    await registry.start_role("vl_perceptor", event_bus, settings)
    await registry.start_role("policy", event_bus, settings)
    await registry.start_role("tool_executor", event_bus, settings)
    await registry.start_role("brain", event_bus, settings)
    await registry.start_role("tts", event_bus, settings)

    logger.info(
        "系统启动完成 | brain_provider=%s | brain_base_url=%s | webrtc=%s:%s | api=%s:%s",
        settings.brain_provider,
        settings.brain_base_url,
        settings.webrtc_host,
        settings.webrtc_port,
        settings.api_host,
        settings.api_port,
    )
    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.info("shutdown_requested")
    finally:
        await api_server.stop()
        await registry.stop_all()
        await event_bus.stop()
        api_task.cancel()
        with suppress(asyncio.CancelledError):
            await api_task
        await bus_task


def main() -> None:
    """同步入口，交给 asyncio 托管异步生命周期。"""

    asyncio.run(run())


if __name__ == "__main__":
    main()
