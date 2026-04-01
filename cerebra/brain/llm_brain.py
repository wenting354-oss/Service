from __future__ import annotations

import logging
import time

from openai import AsyncOpenAI

from brain.base import BrainBase
from brain.rag import RAGRetriever
from core.event_bus import EventBus
from core.types import BrainOutput, Event, EventName

logger = logging.getLogger(__name__)


class LLMBrain(BrainBase):
    """慢环脑模块。

    使用 OpenAI 风格 SDK 调用第三方兼容网关，因此必须配置：
    - provider（供应商标识）
    - base_url（兼容接口地址）
    - api_key（凭据）
    """

    def __init__(self) -> None:
        self.event_bus: EventBus | None = None
        self.client: AsyncOpenAI | None = None
        self.rag: RAGRetriever | None = None
        self.system_prompt = "你是一个实时语音助手。"

    @property
    def name(self) -> str:
        return "llm_brain"

    async def start(self, event_bus: EventBus, config) -> None:
        # 初始化 OpenAI 兼容客户端。注意：兼容协议不代表供应商一定是 OpenAI。
        self.event_bus = event_bus
        self.config = config
        self.client = AsyncOpenAI(base_url=config.brain_base_url, api_key=config.brain_api_key)
        self.system_prompt = "你是一个实时语音助手，回答要短、准确。"
        self.rag = RAGRetriever(config.postgres_dsn, embedding_dim=config.rag_embedding_dim)
        await self.rag.initialize()
        self.event_bus.on(EventName.BRAIN_TRIGGERED, self._on_trigger)

    async def stop(self) -> None:
        if self.event_bus:
            self.event_bus.off(EventName.BRAIN_TRIGGERED, self._on_trigger)
        if self.rag:
            await self.rag.close()

    async def reload(self, new_config) -> None:
        self.config = new_config

    async def think(self, query: str) -> str:
        """执行一次完整思考流程：RAG 检索 + LLM 生成。"""
        if not self.client:
            return "脑模块尚未初始化。"
        rag_ctx = await self.rag.retrieve(query, top_k=3) if self.rag else ""
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"参考资料:\n{rag_ctx}\n\n用户问题: {query}"},
        ]
        result = await self.client.chat.completions.create(
            model=self.config.brain_model,
            messages=messages,
            temperature=self.config.brain_temperature,
            max_tokens=self.config.brain_max_tokens,
        )
        return (result.choices[0].message.content or "").strip()

    async def _on_trigger(self, event: Event) -> None:
        """处理 ask_brain 触发事件，并异步回注 BRAIN_OUTPUT。"""
        query = event.payload.get("query", "")
        if not query:
            return
        start = time.perf_counter()
        try:
            reply = await self.think(query)
        except Exception as exc:  # noqa: BLE001
            logger.exception("脑模块请求失败 | error=%s", str(exc))
            reply = "抱歉，我暂时无法完成这个请求。"

        latency_ms = (time.perf_counter() - start) * 1000
        self.event_bus.emit(Event(name=EventName.BRAIN_OUTPUT, payload=BrainOutput(instruction=reply)))
        self.event_bus.emit(Event(name=EventName.TTS_REQUEST, payload={"text": reply}))
        logger.info(
            "脑模块响应完成 | provider=%s | base_url=%s | latency_ms=%.3f",
            getattr(self.config, "brain_provider", "unknown"),
            self.config.brain_base_url,
            round(latency_ms, 3),
        )
