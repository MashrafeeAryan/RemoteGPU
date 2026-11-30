from remotegpu.errors import PoolError
from remotegpu.protocol import receive, send
from remotegpu.sessions import Worker


async def register(state, member, message, reader, writer):
    entry = state.catalog.describe(member, message)
    if entry.id in state.sessions.workers:
        raise PoolError("busy", "This GPU is already sharing.")
    entry = state.catalog.remember(entry)
    worker = Worker(entry, writer)
    state.sessions.workers[entry.id] = worker
    try:
        await send(writer, {"status": "ok", "device": entry.id})
        while True:
            report = await receive(reader, timeout=None)
            if report.get("type") == "bridge-failed":
                state.routes.fail(worker, report.get("ticket"))
            elif report.get("type") == "released":
                lease = worker.lease
                if lease and lease.closing and report.get("lease") == lease.id:
                    state.sessions.finish(lease)
            else:
                raise PoolError("protocol", "Unexpected GPU worker message.")
    finally:
        state.remove_worker(worker)


async def change_sharing(state, member, identity, paused):
    worker = state.sessions.workers.get(identity) if isinstance(identity, str) else None
    if worker is None or worker.entry.owner != member.id:
        raise PoolError("owner", "Choose an online GPU that belongs to you.")
    if type(paused) is not bool:
        raise PoolError("invalid", "Choose whether to pause sharing.")
    state.catalog.set_paused(worker.entry, paused)
