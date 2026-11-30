from contextlib import contextmanager

from remotegpu.backends import BUILTIN
from remotegpu.builtin_server import builtin_server
from remotegpu.locks import take_lock
from remotegpu.lupine_server import lupine_server
from remotegpu.paths import DATA


@contextmanager
def gpu_server(engine, gpu, port=0):
    serve = builtin_server if engine == BUILTIN else lupine_server
    with take_lock(DATA / "gpus" / f"{gpu.uuid}.lock"), serve(gpu, port) as listener:
        yield listener
