import asyncio
import os
import signal
from contextlib import suppress

from remotegpu.errors import RemoteGpuError


def exit_code(result):
    return result if result >= 0 else 128 - result


async def stop_program(process):
    if process.returncode is not None:
        return
    with suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGTERM)
    try:
        await asyncio.wait_for(process.wait(), 8)
    except asyncio.TimeoutError:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        await process.wait()


async def run_program(command, environment, reservation_reader=None, cwd=None):
    try:
        process = await asyncio.create_subprocess_exec(
            *command, env=environment, cwd=cwd, start_new_session=True,
        )
    except OSError as error:
        raise RemoteGpuError(f"Could not start {command[0]}: {error.strerror}") from error

    wait_program = asyncio.create_task(process.wait())
    tasks = [wait_program]
    if reservation_reader is not None:
        tasks.append(asyncio.create_task(reservation_reader.read(1)))
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        if wait_program in done:
            return exit_code(wait_program.result())
        raise RemoteGpuError("The GPU connection was lost. Your program stopped.")
    finally:
        await stop_program(process)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
