import asyncio
from contextlib import suppress

from remotegpu.protocol import send
from remotegpu.routes import Routes
from remotegpu.sessions import Sessions


class PoolState:
    def __init__(self, members, catalog):
        self.members = members
        self.catalog = catalog
        self.sessions = Sessions()
        self.routes = Routes()

    def listings(self):
        active = {member.id for member in self.members.active()}
        workers = self.sessions.workers
        return [
            entry.message(workers[entry.id].status if entry.id in workers else "offline")
            for entry in self.catalog.entries.values()
            if entry.owner in active
        ]

    async def release(self, lease):
        if lease.closing:
            return
        lease.closing = True
        self.routes.stop(lease)
        if self.sessions.workers.get(lease.worker.entry.id) is lease.worker:
            try:
                await send(lease.worker.writer, {"type": "release", "lease": lease.id})
            except (OSError, asyncio.TimeoutError):
                self.remove_worker(lease.worker)
        else:
            self.sessions.finish(lease)

    def remove_worker(self, worker):
        if self.sessions.workers.get(worker.entry.id) is worker:
            del self.sessions.workers[worker.entry.id]
        if worker.lease is not None:
            self.routes.stop(worker.lease)
            worker.lease.writer.close()
            self.sessions.finish(worker.lease)
        worker.writer.close()

    async def remove_member(self, identity):
        for worker in list(self.sessions.workers.values()):
            if worker.entry.owner == identity:
                self.remove_worker(worker)
        for lease in list(self.sessions.leases.values()):
            if lease.owner == identity:
                lease.writer.close()
                with suppress(OSError):
                    await self.release(lease)
