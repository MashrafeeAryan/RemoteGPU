import re
import secrets
import socket
import time
from contextlib import contextmanager, suppress

from remotegpu.backends import SERVER_IMAGE
from remotegpu.docker_tools import docker, ensure_image
from remotegpu.errors import RemoteGpuError
from remotegpu.gpu_runtime import Endpoint

SERVER_PORT = 14833


def wait_for_port(port):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return
        except OSError:
            time.sleep(0.25)
    raise RemoteGpuError("The Lupine CUDA server did not start. Check its Docker logs.")


def is_running(name):
    try:
        return docker("inspect", "--format", "{{.State.Running}}", name, quiet=True) == "true"
    except RemoteGpuError:
        return False


@contextmanager
def lupine_server(gpu, port):
    ensure_image(SERVER_IMAGE)
    name = "remotegpu-" + secrets.token_hex(8)
    started = False
    try:
        docker(
            "run", "--detach", "--rm", "--name", name, "--gpus", f"device={gpu.uuid}",
            "--env", f"NVIDIA_VISIBLE_DEVICES={gpu.uuid}",
            "--env", "NVIDIA_DRIVER_CAPABILITIES=compute,utility",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--publish", f"127.0.0.1:{port or ''}:{SERVER_PORT}/tcp", SERVER_IMAGE,
        )
        started = True
        mapping = docker("port", name, f"{SERVER_PORT}/tcp")
        match = re.fullmatch(r"127\.0\.0\.1:(\d+)", mapping)
        if not match:
            raise RemoteGpuError("Docker did not return a private port for the GPU.")
        local_port = int(match[1])
        wait_for_port(local_port)
        yield Endpoint(local_port, lambda: is_running(name))
    finally:
        if started:
            try:
                docker("rm", "--force", name, quiet=True)
            except RemoteGpuError as error:
                if "No such container" not in str(error):
                    raise
        else:
            with suppress(RemoteGpuError):
                docker("rm", "--force", name, quiet=True)
