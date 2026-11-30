import fcntl
import os
from contextlib import contextmanager

from remotegpu.errors import RemoteGpuError


@contextmanager
def take_lock(path, wait=False):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        operation = fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB
        try:
            fcntl.flock(fd, operation)
        except BlockingIOError as error:
            raise RemoteGpuError(f"This resource is already in use: {path.stem}.") from error
        yield
    finally:
        os.close(fd)
