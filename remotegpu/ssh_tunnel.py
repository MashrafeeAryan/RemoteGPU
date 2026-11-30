import os
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from remotegpu.errors import RemoteGpuError
from remotegpu.inputs import port
from remotegpu.paths import DEFAULT_GPU_PORT
from remotegpu.ssh_target import ssh_target


@contextmanager
def ssh_tunnel(destination, remote_port):
    destination = ssh_target(destination)
    remote_port = port(remote_port)
    try:
        local_port = port(int(os.environ.get("KERNELRELAY_PORT", DEFAULT_GPU_PORT)))
    except ValueError as error:
        raise RemoteGpuError("KERNELRELAY_PORT must be a numeric port.") from error

    with tempfile.TemporaryDirectory(prefix="remotegpu-", dir="/tmp") as directory:
        socket = Path(directory) / "ssh"
        try:
            subprocess.run([
                "ssh", "-fNT", "-M", "-S", str(socket), "-o", "ControlPersist=no",
                "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=30",
                "-L", f"127.0.0.1:{local_port}:127.0.0.1:{remote_port}", "--", destination,
            ], check=True)
            yield local_port
        except FileNotFoundError as error:
            raise RemoteGpuError("Install OpenSSH to connect directly to a GPU computer.") from error
        finally:
            if socket.is_socket():
                subprocess.run(
                    ["ssh", "-S", str(socket), "-O", "exit", "--", destination],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
                )
