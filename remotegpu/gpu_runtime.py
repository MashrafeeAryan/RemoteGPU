import asyncio
from dataclasses import dataclass
from typing import Callable

from remotegpu.errors import RemoteGpuError


@dataclass(frozen=True)
class Endpoint:
    port: int
    alive: Callable[[], bool]


async def supervise(current_endpoint, operation):
    async def watch():
        while True:
            await asyncio.sleep(5)
            endpoint = current_endpoint()
            if endpoint is not None:
                alive = await asyncio.to_thread(endpoint.alive)
                if not alive and current_endpoint() is endpoint:
                    raise RemoteGpuError("The GPU server stopped. Start it again to share the GPU.")

    active = asyncio.create_task(operation)
    monitor = asyncio.create_task(watch())
    try:
        done, _ = await asyncio.wait((active, monitor), return_when=asyncio.FIRST_COMPLETED)
        if monitor in done:
            monitor.result()
        return active.result()
    finally:
        active.cancel()
        monitor.cancel()
        await asyncio.gather(active, monitor, return_exceptions=True)
