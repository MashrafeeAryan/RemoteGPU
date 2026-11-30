import subprocess

from remotegpu.backends import BUILTIN
from remotegpu.client_library import prepare_client
from remotegpu.env import library_environment
from remotegpu.paths import PROJECT


def build_target(target):
    subprocess.run(["make", "-s", "-C", str(PROJECT), target], check=True)


def prepare_application(engine):
    if engine == BUILTIN:
        build_target("build/client/libcuda.so")
        return PROJECT / "build" / "client"
    return prepare_client()


def environment_for(engine, libraries, address, port):
    if engine == BUILTIN:
        return library_environment(libraries, {
            "KERNELRELAY_HOST": address, "KERNELRELAY_PORT": str(port),
            "CUDA_VISIBLE_DEVICES": "0",
        })
    endpoint = f"http://{address}:{port}"
    environment = library_environment(libraries, {"LUPINE_SERVER": endpoint, "CUDA_VISIBLE_DEVICES": "0"})
    environment.pop("LUPINE_LIBDIR", None)
    return environment
