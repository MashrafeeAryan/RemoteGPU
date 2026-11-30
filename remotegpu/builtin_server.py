import os
import re
import selectors
import subprocess
from contextlib import contextmanager

from remotegpu.errors import RemoteGpuError
from remotegpu.gpu_runtime import Endpoint
from remotegpu.launch_environment import build_target
from remotegpu.paths import PROJECT
from remotegpu.processes import stop_process

LISTENER = re.compile(r"^KernelRelay listening on 127\.0\.0\.1:(\d+)")


@contextmanager
def builtin_server(gpu, port):
    build_target("build/kernelrelay-server")
    child = subprocess.Popen([
        str(PROJECT / "build" / "kernelrelay-server"), "--device", "0", "--port", str(port),
    ], stdout=subprocess.PIPE, text=True, start_new_session=True,
        env={**os.environ, "CUDA_VISIBLE_DEVICES": gpu.uuid})
    try:
        with selectors.DefaultSelector() as ready:
            ready.register(child.stdout, selectors.EVENT_READ)
            if not ready.select(timeout=30):
                raise RemoteGpuError("The built-in CUDA server did not start.")
            line = child.stdout.readline()
        match = LISTENER.match(line)
        if not match:
            raise RemoteGpuError("The built-in CUDA server could not open its port.")
        yield Endpoint(int(match[1]), lambda: child.poll() is None)
    finally:
        stop_process(child)
        child.stdout.close()
