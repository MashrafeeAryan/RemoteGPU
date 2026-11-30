from contextlib import contextmanager

from remotegpu.backends import BUILTIN
from remotegpu.builtin_server import builtin_server
from remotegpu.locks import take_lock
from remotegpu.lupine_server import lupine_server
from remotegpu.paths import DATA


class SharedBackend:
    def __init__(self, engine, gpu):
        self.gpu = gpu
        self.serve = builtin_server if engine == BUILTIN else lupine_server
        self.context = None
        self.endpoint = None

    def start(self):
        context = self.serve(self.gpu, 0)
        self.endpoint = context.__enter__()
        self.context = context

    def stop(self):
        self.endpoint = None
        context, self.context = self.context, None
        if context is not None:
            context.__exit__(None, None, None)

    def reset(self):
        self.stop()
        self.start()

    def current(self):
        return self.endpoint


@contextmanager
def shared_backend(engine, gpu):
    with take_lock(DATA / "gpus" / f"{gpu.uuid}.lock"):
        backend = SharedBackend(engine, gpu)
        backend.start()
        try:
            yield backend
        finally:
            backend.stop()
