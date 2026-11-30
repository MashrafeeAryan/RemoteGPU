import ipaddress
import re

from remotegpu.errors import RemoteGpuError

HOSTNAME = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9.-]{0,251}[a-zA-Z0-9])?")


def host(value):
    if not isinstance(value, str):
        raise RemoteGpuError("Enter a pool hostname or IP address.")
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        if not HOSTNAME.fullmatch(value):
            raise RemoteGpuError("Enter a pool hostname or IP address.") from None
        return value.lower()


def port(value):
    if type(value) is not int or not 1 <= value <= 65535:
        raise RemoteGpuError("The port must be between 1 and 65535.")
    return value


def display_name(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 64:
        raise RemoteGpuError("Names must contain 1–64 characters.")
    if any(not char.isprintable() for char in value):
        raise RemoteGpuError("Names may only contain printable characters.")
    return value.strip()


def device_index(value):
    if type(value) is not int or not 0 <= value < 1024:
        raise RemoteGpuError("Enter a valid GPU number.")
    return value
