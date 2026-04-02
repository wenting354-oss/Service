from __future__ import annotations

import logging
import json
import time
from typing import Any
import asyncio

from fastapi import FastAPI, Request
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
import uvicorn
import httpx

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

        @app.post("/api/query")
        async def handle_query(payload: dict[str, Any]) -> dict[str, Any]:
            query_text = str(payload.get("query") or "").strip()
            session_id = payload.get("session_id")
            user_id = payload.get("user_id")

            if not query_text:
                return {"status": "error", "reply": "query 不能为空"}

            brain = self.registry.get_instance("brain")
            if brain and hasattr(brain, "think"):
                try:
                    reply = await brain.think(query_text)
                except Exception as exc:  # noqa: BLE001
                    logger.exception("脑模块处理失败: %s", exc)
                    reply = f"你说的是：{query_text}"
            else:
                reply = f"你说的是：{query_text}"

            # 业务相关持久化通过 ruoyi-cerebra 统一入库。
            asyncio.create_task(self._callback_biz_persist(query_text, reply, session_id, user_id))
            return {
                "status": "success",
                "reply": reply,
                "session_id": session_id,
                "user_id": user_id,
            }

        @app.get("/api/query/stream")
        async def query_stream(query: str = "", session_id: str | None = None, user_id: str | None = None):
            async def event_gen():
                yield "event: start\\ndata: {\"message\":\"stream started\"}\\n\\n"
                result = await handle_query({"query": query, "session_id": session_id, "user_id": user_id})
                reply = str(result.get("reply") or "")
                for ch in reply:
                    yield f"event: BRAIN_TOKEN\\ndata: {json.dumps({'token': ch, 'sessionId': session_id}, ensure_ascii=False)}\\n\\n"
                    await asyncio.sleep(0.01)
                yield f"event: BRAIN_OUTPUT\\ndata: {json.dumps(result, ensure_ascii=False)}\\n\\n"
                yield "event: done\\ndata: {\"message\":\"stream finished\"}\\n\\n"

            return StreamingResponse(event_gen(), media_type="text/event-stream")

        @app.websocket("/ws/session/{session_id}")
        async def ws_session(websocket: WebSocket, session_id: str):
            await websocket.accept()
            await websocket.send_json({
                "eventType": "WS_CONNECTED",
                "sessionId": session_id,
                "payload": {"message": "cerebra ws connected"},
            })
            try:
                while True:
                    payload = await websocket.receive_json()
                    msg_type = str(payload.get("type") or "")
                    if msg_type == "ping":
                        await websocket.send_json({
                            "eventType": "PONG",
                            "sessionId": session_id,
                            "payload": {"ts": int(time.time() * 1000)},
                        })
                        continue

                    if msg_type == "query":
                        query_text = str(payload.get("query") or "").strip()
                        if not query_text:
                            await websocket.send_json({
                                "eventType": "ERROR",
                                "sessionId": session_id,
                                "payload": {"message": "query 不能为空"},
                            })
                            continue

                        await websocket.send_json({
                            "eventType": "ASR_FINAL",
                            "sessionId": session_id,
                            "payload": {"text": query_text},
                        })
                        await websocket.send_json({
                            "eventType": "ACTION_READY",
                            "sessionId": session_id,
                            "payload": {"action": "TOOL_CALL", "tool": "ask_brain"},
                        })

                        result = await handle_query({
                            "query": query_text,
                            "session_id": session_id,
                            "user_id": payload.get("userId"),
                        })
                        reply = str(result.get("reply") or "")
                        for ch in reply:
                            await websocket.send_json({
                                "eventType": "BRAIN_TOKEN",
                                "sessionId": session_id,
                                "payload": {"token": ch},
                            })
                            await asyncio.sleep(0.01)
                        await websocket.send_json({
                            "eventType": "BRAIN_OUTPUT",
                            "sessionId": session_id,
                            "payload": {"reply": reply},
                        })
                        await websocket.send_json({
                            "eventType": "TTS_REQUEST",
                            "sessionId": session_id,
                            "payload": {"text": reply},
                        })
                        await websocket.send_json({
                            "eventType": "TTS_AUDIO_READY",
                            "sessionId": session_id,
                            "payload": {"sampleRate": 16000},
                        })

            except WebSocketDisconnect:
                logger.info("ws disconnected, session_id=%s", session_id)
            except Exception as exc:  # noqa: BLE001
                logger.exception("ws session error: %s", exc)
                await websocket.close(code=1011)

        return app

    async def _callback_biz_persist(self, query: str, reply: str, session_id: str | None, user_id: str | None) -> None:
        callback_url = getattr(self.settings, "ruoyi_cerebra_callback_url", "")
        if not callback_url:
            return
        payload = {
            "query": query,
            "sessionId": session_id,
            "userId": user_id,
            "reply": reply,
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(callback_url, json=payload)
        except Exception as exc:  # noqa: BLE001
            logger.warning("回调 ruoyi-cerebra 业务持久化失败: %s", exc)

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
