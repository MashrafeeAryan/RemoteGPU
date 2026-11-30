import asyncio
from contextlib import suppress

from remotegpu.launch_environment import environment_for, prepare_application
from remotegpu.local_bridge import local_bridge
from remotegpu.protocol import send
from remotegpu.reservation import reservation
from remotegpu.run_program import run_program


async def run_from_pool(profile, engine, device, minimum_mib, wait, command, cwd=None):
    libraries = await asyncio.to_thread(prepare_application, engine)
    async with reservation(profile, engine, device, minimum_mib, wait) as ((reader, writer), reply):
        selected = reply["device"]
        print(f"Using {selected['gpu']['model']} on {selected['name']}.", flush=True)
        try:
            async with local_bridge(profile, reply["lease"]) as port:
                environment = environment_for(engine, libraries, "127.0.0.1", port)
                return await run_program(command, environment, reader, cwd)
        finally:
            with suppress(OSError, asyncio.TimeoutError):
                await send(writer, {"type": "release"})
