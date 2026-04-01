import asyncio

import pytest

from core.event_bus import EventBus
from core.types import Event, EventName


@pytest.mark.asyncio
async def test_event_bus_emit_and_handle():
    bus = EventBus(debug=False)
    seen = asyncio.Event()

    async def handler(event):
        if event.payload.get("ok"):
            seen.set()

    bus.on(EventName.ASR_FINAL, handler)
    task = asyncio.create_task(bus.start())
    bus.emit(Event(name=EventName.ASR_FINAL, payload={"ok": True}))
    await asyncio.wait_for(seen.wait(), timeout=1)
    await bus.stop()
    await task
