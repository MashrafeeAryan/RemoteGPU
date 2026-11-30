import asyncio
import time
from contextlib import AsyncExitStack, asynccontextmanager

from remotegpu.errors import PoolError
from remotegpu.pool_client import open_request


@asynccontextmanager
async def reservation(profile, engine, device, minimum_mib, wait):
    deadline = time.monotonic() + wait
    announced = False
    async with AsyncExitStack() as exit_scope:
        while True:
            try:
                peer, response = await exit_scope.enter_async_context(open_request(
                    profile, "reserve", engine=engine, device=device, minimum_mib=minimum_mib,
                ))
            except PoolError as error:
                remaining = deadline - time.monotonic()
                if error.code != "busy" or remaining <= 0:
                    raise
                if not announced:
                    print("Waiting for an available GPU…", flush=True)
                    announced = True
                await asyncio.sleep(min(2, remaining))
            else:
                break
        yield peer, response
