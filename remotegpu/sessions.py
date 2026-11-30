from dataclasses import dataclass, field
from secrets import token_urlsafe

from remotegpu.errors import PoolError
from remotegpu.scheduling import select_gpu

MAX_CONNECTIONS = 64


@dataclass
class Worker:
    entry: object
    writer: object
    lease: object = None

    @property
    def paused(self):
        return self.entry.paused

    @property
    def status(self):
        if self.lease is not None:
            return "busy"
        return "paused" if self.paused else "available"


@dataclass
class Lease:
    id: str
    owner: str
    worker: Worker
    writer: object
    routes: set = field(default_factory=set)
    closing: bool = False


class Sessions:
    def __init__(self):
        self.workers = {}
        self.leases = {}

    def reserve(self, member, writer, message):
        worker = select_gpu(
            self.workers.values(), message.get("device"), message.get("engine"),
            message.get("minimum_mib", 0),
        )
        lease = Lease(token_urlsafe(32), member.id, worker, writer)
        worker.lease = self.leases[lease.id] = lease
        return lease

    def use(self, member, identity):
        lease = self.leases.get(identity) if isinstance(identity, str) else None
        if lease is None or lease.owner != member.id or lease.closing:
            raise PoolError("lease", "The GPU session has ended.")
        if len(lease.routes) >= MAX_CONNECTIONS:
            raise PoolError("busy", "Too many connections to this GPU.")
        return lease

    def finish(self, lease):
        self.leases.pop(lease.id, None)
        if lease.worker.lease is lease:
            lease.worker.lease = None
