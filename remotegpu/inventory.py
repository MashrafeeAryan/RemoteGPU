import csv
import re
import subprocess
from dataclasses import asdict, dataclass

from remotegpu.errors import RemoteGpuError
from remotegpu.inputs import device_index, display_name

GPU_UUID = re.compile(r"GPU-[0-9a-fA-F-]{36}")


@dataclass(frozen=True)
class Gpu:
    index: int
    uuid: str
    model: str
    memory_mib: int

    def message(self):
        return asdict(self)

    @classmethod
    def from_message(cls, data):
        if not isinstance(data, dict):
            raise RemoteGpuError("The GPU description is invalid.")
        index = device_index(data.get("index"))
        uuid = data.get("uuid")
        if not isinstance(uuid, str) or not GPU_UUID.fullmatch(uuid):
            raise RemoteGpuError("The GPU must be an NVIDIA device with a valid UUID.")
        model = display_name(data.get("model"))
        memory = data.get("memory_mib")
        if type(memory) is not int or not 1 <= memory <= 16 * 1024 * 1024:
            raise RemoteGpuError("The GPU memory value is invalid.")
        return cls(index, uuid, model, memory)


def discover():
    try:
        result = subprocess.run([
            "nvidia-smi", "--query-gpu=index,uuid,name,memory.total",
            "--format=csv,noheader,nounits",
        ], check=True, capture_output=True, text=True, timeout=15)
        devices = [
            Gpu.from_message({
                "index": int(index), "uuid": uuid, "model": model, "memory_mib": int(memory),
            })
            for index, uuid, model, memory in csv.reader(
                result.stdout.splitlines(), skipinitialspace=True
            )
        ]
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise RemoteGpuError("No NVIDIA GPU could be read. Check the NVIDIA driver.") from error
    if not devices:
        raise RemoteGpuError("No NVIDIA GPUs were found.")
    return devices


def choose_device(index):
    for gpu in discover():
        if gpu.index == index:
            return gpu
    raise RemoteGpuError(f"NVIDIA GPU {index} was not found.")
