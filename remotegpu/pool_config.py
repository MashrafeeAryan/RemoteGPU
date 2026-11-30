import json
from dataclasses import dataclass
from pathlib import Path

from remotegpu.errors import RemoteGpuError
from remotegpu.inputs import host, port
from remotegpu.paths import POOL_DIRECTORY


@dataclass(frozen=True)
class PoolConfig:
    address: str
    port: int
    directory: Path

    @property
    def certificate(self):
        return self.directory / "pool.pem"

    @property
    def key(self):
        return self.directory / "pool-key.pem"

    @property
    def members(self):
        return self.directory / "members.sqlite"

    @classmethod
    def load(cls, directory=POOL_DIRECTORY):
        try:
            settings = json.loads((directory / "pool.json").read_text())
            return cls(host(settings["host"]), port(settings["port"]), directory)
        except (KeyError, ValueError, OSError) as error:
            raise RemoteGpuError("Create a pool before starting its service.") from error
