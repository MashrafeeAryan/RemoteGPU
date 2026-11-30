import base64
import binascii
import json
import re

from remotegpu.errors import RemoteGpuError
from remotegpu.inputs import host, port

PREFIX = "remotegpu:"
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")


def valid_token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def encode_invite(address, number, certificate, ticket):
    invite = {"host": host(address), "port": port(number), "certificate": certificate, "ticket": ticket}
    encoded = base64.urlsafe_b64encode(json.dumps(invite, separators=(",", ":")).encode())
    return PREFIX + encoded.decode()


def decode_invite(text):
    if not text.startswith(PREFIX) or len(text) > 16_384:
        raise RemoteGpuError("Paste a RemoteGPU invitation.")
    try:
        contents = base64.b64decode(text[len(PREFIX):], altchars=b"-_", validate=True)
        invite = json.loads(contents)
        result = {
            "host": host(invite["host"]),
            "port": port(invite["port"]),
            "certificate": invite["certificate"],
            "ticket": invite["ticket"],
        }
    except (ValueError, TypeError, KeyError, binascii.Error) as error:
        raise RemoteGpuError("The RemoteGPU invitation is invalid.") from error
    if not valid_token(result["ticket"]):
        raise RemoteGpuError("The RemoteGPU invitation has an invalid code.")
    return result
