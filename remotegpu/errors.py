class RemoteGpuError(Exception):
    """An operation failed in a way the user can act on."""


class PoolError(RemoteGpuError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
