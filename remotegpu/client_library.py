import tempfile
from contextlib import suppress
from pathlib import Path

from remotegpu.backends import CLIENT_IMAGE
from remotegpu.docker_tools import docker, ensure_image
from remotegpu.errors import RemoteGpuError
from remotegpu.locks import take_lock
from remotegpu.paths import CLIENT_LIBRARY


def installed_client():
    return CLIENT_LIBRARY / CLIENT_IMAGE[-16:]


def prepare_client():
    destination = installed_client()
    if (destination / "libcuda.so.1").is_file():
        return destination
    with take_lock(CLIENT_LIBRARY / "install.lock", wait=True):
        if (destination / "libcuda.so.1").is_file():
            return destination
        ensure_image(CLIENT_IMAGE)
        container = docker("create", CLIENT_IMAGE)
        try:
            with tempfile.TemporaryDirectory(dir=CLIENT_LIBRARY) as temporary:
                files = Path(temporary) / "lib"
                files.mkdir()
                docker("cp", f"{container}:/opt/lupine/lib/.", str(files))
                if not (files / "libcuda.so.1").is_file():
                    raise RemoteGpuError("The pinned CUDA image is missing libcuda.so.1.")
                files.rename(destination)
        finally:
            with suppress(RemoteGpuError):
                docker("rm", container, quiet=True)
    return destination
