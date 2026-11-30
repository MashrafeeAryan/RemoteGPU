import asyncio

from remotegpu.errors import PoolError, RemoteGpuError
from remotegpu.pool_client import open_request
from remotegpu.protocol import receive, send
from remotegpu.worker_bridge import serve_bridge


async def stop_bridges(bridges, lease=None):
    active = [task for identity, task in tuple(bridges.values()) if lease is None or identity == lease]
    for task in active:
        task.cancel()
    await asyncio.gather(*active, return_exceptions=True)


async def registered(profile, name, engine, gpu, backend):
    bridges = {}
    dirty = False
    async with open_request(
        profile, "register", name=name, engine=engine, gpu=gpu.message(),
    ) as ((reader, writer), response):
        print(f"Sharing {gpu.model} as {name} ({response['device']}).", flush=True)
        try:
            while True:
                message = await receive(reader, timeout=None)
                if message.get("type") == "bridge":
                    ticket, lease = message["ticket"], message["lease"]
                    dirty = True
                    task = asyncio.create_task(serve_bridge(
                        profile, backend.current().port, ticket, writer,
                    ))
                    bridges[ticket] = (lease, task)
                    task.add_done_callback(lambda _, key=ticket: bridges.pop(key, None))
                elif message.get("type") == "release":
                    await stop_bridges(bridges, message["lease"])
                    if dirty:
                        dirty = False
                        await asyncio.to_thread(backend.reset)
                    await send(writer, {"type": "released", "lease": message["lease"]})
                else:
                    raise RemoteGpuError("Unexpected message from the pool coordinator.")
        finally:
            await stop_bridges(bridges)
            if dirty:
                await asyncio.to_thread(backend.reset)


async def share(profile, name, engine, gpu, backend):
    while True:
        try:
            await registered(profile, name, engine, gpu, backend)
        except PoolError as error:
            if error.code not in ("offline", "busy"):
                raise
        except (EOFError, asyncio.TimeoutError, OSError):
            pass
        print("Waiting to reconnect to the pool…", flush=True)
        await asyncio.sleep(3)
