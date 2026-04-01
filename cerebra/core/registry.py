from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from core.event_bus import EventBus
from core.lifecycle import ModuleBase
from core.types import Event, EventName

logger = logging.getLogger(__name__)


@dataclass
class RoleBinding:
    role: str
    impl: type[ModuleBase]


class ModuleRegistry:
    def __init__(self) -> None:
        self._bindings: dict[str, type[ModuleBase]] = {}
        self._instances: dict[str, ModuleBase] = {}

    def register(self, role: str, impl: type[ModuleBase]) -> None:
        self._bindings[role] = impl

    def get_binding(self, role: str) -> type[ModuleBase] | None:
        return self._bindings.get(role)

    def get_instance(self, role: str) -> ModuleBase | None:
        return self._instances.get(role)

    async def start_role(self, role: str, event_bus: EventBus, config: Any) -> ModuleBase:
        impl = self._bindings[role]
        instance = impl()
        await instance.start(event_bus, config)
        self._instances[role] = instance
        logger.info("模块启动成功 | role=%s | module=%s", role, instance.name)
        return instance

    async def swap(
        self,
        role: str,
        new_impl: type[ModuleBase],
        event_bus: EventBus,
        config: Any,
    ) -> ModuleBase:
        prev = self._instances.get(role)
        if prev:
            await prev.stop()

        self._bindings[role] = new_impl
        nxt = new_impl()
        await nxt.start(event_bus, config)
        self._instances[role] = nxt

        event_bus.emit(
            Event(
                name=EventName.MODULE_SWAPPED,
                payload={
                    "role": role,
                    "from": getattr(prev, "name", None),
                    "to": nxt.name,
                },
            )
        )
        logger.info(
            "模块热切换完成 | role=%s | from=%s | to=%s",
            role,
            getattr(prev, "name", None),
            nxt.name,
        )
        return nxt

    async def stop_all(self) -> None:
        for role, module in list(self._instances.items()):
            await module.stop()
            logger.info("模块停止完成 | role=%s | module=%s", role, module.name)
        self._instances.clear()

    def snapshot(self) -> dict[str, dict[str, str | None]]:
        """返回注册绑定和当前实例信息，用于状态接口。"""
        return {
            "bindings": {role: impl.__name__ for role, impl in self._bindings.items()},
            "instances": {role: getattr(module, "name", None) for role, module in self._instances.items()},
        }
