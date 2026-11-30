import hashlib
import json
from dataclasses import dataclass

from remotegpu.backends import engine
from remotegpu.inputs import display_name
from remotegpu.inventory import Gpu
from remotegpu.private_files import write_json


@dataclass
class Entry:
    id: str
    owner: str
    name: str
    gpu: Gpu
    engine: str
    paused: bool = False

    def message(self, status):
        return {
            "id": self.id, "owner": self.owner, "name": self.name,
            "gpu": self.gpu.message(), "engine": self.engine, "status": status,
            "paused": self.paused,
        }


class Catalog:
    def __init__(self, path):
        self.path = path
        self.entries = {}
        if path.exists():
            for item in json.loads(path.read_text()):
                entry = Entry(
                    item["id"], item["owner"], item["name"], Gpu.from_message(item["gpu"]),
                    engine(item["engine"]), item.get("paused", False),
                )
                self.entries[entry.id] = entry

    def describe(self, member, message):
        gpu = Gpu.from_message(message.get("gpu"))
        identity = hashlib.sha256(f"{member.id}:{gpu.uuid}".encode()).hexdigest()[:20]
        return Entry(
            identity, member.id, display_name(message.get("name")), gpu,
            engine(message.get("engine")),
        )

    def remember(self, entry):
        previous = self.entries.get(entry.id)
        if previous is not None:
            entry.paused = previous.paused
        if previous == entry:
            return previous
        self.entries[entry.id] = entry
        try:
            self.save()
        except OSError:
            if previous is None:
                del self.entries[entry.id]
            else:
                self.entries[entry.id] = previous
            raise
        return entry

    def set_paused(self, entry, paused):
        old = entry.paused
        entry.paused = paused
        try:
            self.save()
        except OSError:
            entry.paused = old
            raise

    def save(self):
        write_json(self.path, [item.message("offline") for item in self.entries.values()])
