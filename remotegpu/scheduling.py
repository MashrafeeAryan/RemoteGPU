from remotegpu.backends import engine
from remotegpu.errors import PoolError


def select_gpu(workers, requested, desired_engine, minimum_mib):
    desired_engine = engine(desired_engine)
    if type(minimum_mib) is not int or minimum_mib < 0:
        raise PoolError("invalid", "Set GPU memory to zero or a positive number.")
    if requested is not None and not isinstance(requested, str):
        raise PoolError("invalid", "Pick a GPU from the list.")

    eligible = [
        worker for worker in workers
        if (requested is None or worker.entry.id == requested)
        and worker.entry.engine == desired_engine
        and worker.entry.gpu.memory_mib >= minimum_mib
        and not worker.paused
        and worker.lease is None
    ]
    if not eligible:
        raise PoolError("busy", "No matching GPU is available.")
    return min(eligible, key=lambda worker: (worker.entry.gpu.memory_mib, worker.entry.id))
