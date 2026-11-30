import asyncio
from contextlib import suppress

BUFFER_SIZE = 64 * 1024


async def close(writer):
    if writer is None:
        return
    writer.close()
    with suppress(asyncio.TimeoutError, OSError):
        await asyncio.wait_for(writer.wait_closed(), 3)


async def copy(reader, writer):
    while data := await reader.read(BUFFER_SIZE):
        writer.write(data)
        await writer.drain()


async def relay(left, right):
    left_reader, left_writer = left
    right_reader, right_writer = right
    tasks = (
        asyncio.create_task(copy(left_reader, right_writer)),
        asyncio.create_task(copy(right_reader, left_writer)),
    )
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
