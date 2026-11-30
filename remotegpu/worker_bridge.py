import asyncio
from contextlib import suppress

from remotegpu.errors import RemoteGpuError
from remotegpu.pool_client import open_request
from remotegpu.protocol import send
from remotegpu.relay import close, relay


async def serve_bridge(profile, port, ticket, control):
    local = None
    try:
        local = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port), 10)
        async with open_request(profile, "attach", ticket=ticket) as (bridge, _):
            await relay(local, bridge)
    except (OSError, asyncio.TimeoutError, RemoteGpuError, EOFError):
        with suppress(OSError, asyncio.TimeoutError):
            await send(control, {"type": "bridge-failed", "ticket": ticket})
    finally:
        if local is not None:
            await close(local[1])
