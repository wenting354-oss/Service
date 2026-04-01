from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import FastAPI, Request
import uvicorn

from config.settings import Settings
from core.event_bus import EventBus
from core.registry import ModuleRegistry

logger = logging.getLogger(__name__)


class APIServer:
    """提供后端状态、监控与运维接口。"""

    def __init__(self, settings: Settings, event_bus: EventBus, registry: ModuleRegistry) -> None:
        self.settings = settings
        self.event_bus = event_bus
        self.registry = registry
        self.started_at = time.time()
        self.request_count = 0
        self._server: uvicorn.Server | None = None
        self.app = self._build_app()

    def _build_app(self) -> FastAPI:
        app = FastAPI(title="Cerebra Backend API", version="0.1.0")

        @app.middleware("http")
        async def count_requests(request: Request, call_next):
            self.request_count += 1
            response = await call_next(request)
            return response

        @app.get("/health")
        async def health() -> dict[str, Any]:
            return {
                "status": "ok",
                "message": "服务健康",
                "uptime_sec": round(time.time() - self.started_at, 3),
            }

        @app.get("/status")
        async def status() -> dict[str, Any]:
            return {
                "app": {
                    "name": self.settings.app_name,
                    "env": self.settings.app_env,
                    "log_level": self.settings.log_level,
                },
                "brain": {
                    "provider": self.settings.brain_provider,
                    "base_url": self.settings.brain_base_url,
                    "model": self.settings.brain_model,
                },
                "modules": self.registry.snapshot(),
                "event_bus": self.event_bus.snapshot(),
                "uptime_sec": round(time.time() - self.started_at, 3),
            }

        @app.get("/metrics")
        async def metrics() -> dict[str, Any]:
            bus = self.event_bus.snapshot()
            return {
                "requests_total": self.request_count,
                "event_emitted_total": bus["emitted_total"],
                "event_processed_total": bus["processed_total"],
                "event_error_total": bus["error_total"],
                "event_queue_size": bus["queue_size"],
                "active_modules": len(self.registry.snapshot().get("instances", {})),
            }

        return app

    async def start(self) -> None:
        """启动 API 服务，作为系统后台的一部分常驻。"""
        config = uvicorn.Config(
            self.app,
            host=self.settings.api_host,
            port=self.settings.api_port,
            log_level=str(self.settings.log_level).lower(),
            access_log=False,
        )
        self._server = uvicorn.Server(config)
        logger.info("启动后端 API 服务，监听 %s:%s", self.settings.api_host, self.settings.api_port)
        await self._server.serve()

    async def stop(self) -> None:
        if self._server is not None:
            logger.info("收到停止信号，准备关闭 API 服务")
            self._server.should_exit = True
