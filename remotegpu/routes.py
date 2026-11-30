import asyncio
from dataclasses import dataclass, field
from secrets import token_urlsafe

from remotegpu.errors import PoolError
from remotegpu.protocol import send
from remotegpu.relay import relay

ATTACH_TIMEOUT = 20


@dataclass
class Route:
    ticket: str
    lease: object
    client: tuple
    ready: asyncio.Future
    finished: asyncio.Event = field(default_factory=asyncio.Event)
    worker: tuple | None = None

    def stop(self):
        if not self.ready.done():
            self.ready.cancel()
        self.finished.set()
        self.client[1].close()
        if self.worker:
            self.worker[1].close()


class Routes:
    def __init__(self):
        self.active = {}

    async def open(self, lease, peer):
        ticket = token_urlsafe(32)
        route = Route(ticket, lease, peer, asyncio.get_running_loop().create_future())
        self.active[ticket] = route
        lease.routes.add(ticket)
        try:
            await send(lease.worker.writer, {"type": "bridge", "lease": lease.id, "ticket": ticket})
            try:
                worker = await asyncio.wait_for(route.ready, ATTACH_TIMEOUT)
            except asyncio.TimeoutError as error:
                raise PoolError("worker", "The GPU computer could not open the connection.") from error
            await send(peer[1], {"status": "ok"})
            await relay(peer, worker)
        finally:
            self.active.pop(ticket, None)
            lease.routes.discard(ticket)
            route.finished.set()
            if route.worker:
                route.worker[1].close()

    async def attach(self, member, ticket, peer):
        route = self.active.get(ticket) if isinstance(ticket, str) else None
        if (route is None or route.lease.worker.entry.owner != member.id
                or route.lease.closing or route.ready.done() or route.worker is not None):
            raise PoolError("route", "This GPU connection is no longer available.")
        route.worker = peer
        await send(peer[1], {"status": "ok"})
        if route.ready.done():
            return
        route.ready.set_result(peer)
        await route.finished.wait()

    def fail(self, worker, ticket):
        route = self.active.get(ticket) if isinstance(ticket, str) else None
        if route and route.lease.worker is worker and not route.ready.done():
            route.ready.set_exception(PoolError("worker", "The GPU server could not open a connection."))

    def stop(self, lease):
        for ticket in tuple(lease.routes):
            if route := self.active.get(ticket):
                route.stop()
