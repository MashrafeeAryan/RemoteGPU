import asyncio
import signal


async def run_controlled(coroutine):
    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    loop.add_signal_handler(signal.SIGTERM, task.cancel)
    try:
        return await coroutine
    finally:
        loop.remove_signal_handler(signal.SIGTERM)


def run_async(coroutine):
    return asyncio.run(run_controlled(coroutine))
