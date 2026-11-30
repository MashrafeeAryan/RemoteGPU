import json
from pathlib import Path

from remotegpu.errors import RemoteGpuError
from remotegpu.locks import take_lock
from remotegpu.paths import PROFILE_FILE
from remotegpu.private_files import write_json
from remotegpu.ssh_target import ssh_target


def read_settings(path=PROFILE_FILE):
    try:
        settings = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (ValueError, OSError) as error:
        raise RemoteGpuError("Could not load the RemoteGPU settings.") from error
    if not isinstance(settings, dict):
        raise RemoteGpuError("The RemoteGPU settings are invalid.")
    return settings


def set_membership(membership):
    update("membership", membership)


def save_direct_target(destination):
    update("direct_target", ssh_target(destination))


def update(key, value):
    with take_lock(PROFILE_FILE.with_suffix(".lock"), wait=True):
        settings = read_settings()
        settings[key] = value
        write_json(PROFILE_FILE, settings)


def get_membership(settings=None):
    settings = read_settings() if settings is None else settings
    membership = settings.get("membership")
    if not membership:
        raise RemoteGpuError("Join a pool with an invite first.")
    return membership
