from remotegpu.errors import PoolError
from remotegpu.protocol import receive, send


async def reserve(state, member, message, reader, writer):
    lease = state.sessions.reserve(member, writer, message)
    try:
        await send(writer, {
            "status": "ok", "lease": lease.id, "device": lease.worker.entry.message("busy"),
        })
        message = await receive(reader, timeout=None)
        if message.get("type") != "release":
            raise PoolError("protocol", "Unexpected GPU session message.")
    finally:
        await state.release(lease)


async def bridge(state, member, message, reader, writer):
    lease = state.sessions.use(member, message.get("lease"))
    await state.routes.open(lease, (reader, writer))
