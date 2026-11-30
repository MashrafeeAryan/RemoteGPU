import asyncio
import json

from remotegpu.errors import PoolError

CONTROL_LIMIT = 32 * 1024
CONTROL_TIMEOUT = 15


async def receive(reader, timeout=CONTROL_TIMEOUT):
    try:
        line = await asyncio.wait_for(reader.readline(), timeout)
        if not line:
            raise EOFError("Connection closed.")
        if len(line) > CONTROL_LIMIT or not line.endswith(b"\n"):
            raise PoolError("protocol", "Invalid pool message.")
        message = json.loads(line)
    except ValueError as error:
        raise PoolError("protocol", "Invalid pool message.") from error
    if not isinstance(message, dict):
        raise PoolError("protocol", "Invalid pool message.")
    return message


async def send(writer, message):
    line = json.dumps(message, ensure_ascii=True, separators=(",", ":")).encode() + b"\n"
    if len(line) > CONTROL_LIMIT:
        raise PoolError("protocol", "Pool message is too large.")
    writer.write(line)
    await asyncio.wait_for(writer.drain(), CONTROL_TIMEOUT)


def require_ok(message):
    if message.get("status") != "ok":
        raise PoolError(message.get("code", "protocol"), message.get("error", "Invalid pool reply."))
    return message
