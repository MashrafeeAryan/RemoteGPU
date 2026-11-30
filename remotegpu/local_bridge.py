import asyncio
import sys
from contextlib import asynccontextmanager

from remotegpu.errors import RemoteGpuError
from remotegpu.pool_client import open_request
from remotegpu.relay import close, relay


@asynccontextmanager
async def local_bridge(profile, lease):
    active = set()

    async def connected(reader, writer):
        try:
            async with open_request(profile, "bridge", lease=lease) as (peer, _):
                await relay((reader, writer), peer)
        except (RemoteGpuError, EOFError, OSError, asyncio.TimeoutError) as error:
            print(f"GPU connection: {error}", file=sys.stderr, flush=True)
        finally:
            await close(writer)

    def accepted(reader, writer):
        task = asyncio.create_task(connected(reader, writer))
        active.add(task)
        task.add_done_callback(active.discard)

    listener = await asyncio.start_server(accepted, "127.0.0.1", 0)
    try:
        async with listener:
            yield listener.sockets[0].getsockname()[1]
    finally:
        for task in tuple(active):
            task.cancel()
        await asyncio.gather(*active, return_exceptions=True)
