import json
import shutil
import tempfile

from remotegpu.certificates import generate_certificate
from remotegpu.errors import RemoteGpuError
from remotegpu.inputs import display_name, host, port
from remotegpu.members import Members
from remotegpu.paths import POOL_DIRECTORY
from remotegpu.private_files import write_json
from remotegpu.settings import set_membership


def initialize(address, number, name, directory=POOL_DIRECTORY):
    address, number, name = host(address), port(number), display_name(name)
    if directory.exists():
        raise RemoteGpuError("A pool already exists on this computer.")

    directory.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    staging = type(directory)(tempfile.mkdtemp(prefix="pool-", dir=directory.parent))
    try:
        generate_certificate(staging, address)
        members = Members(staging / "members.sqlite")
        try:
            with members.db:
                owner, key = members.add_member(name, admin=True)
        finally:
            members.db.close()
        write_json(staging / "pool.json", {"host": address, "port": number})
        membership = {
            "host": address, "port": number, "name": owner.name, "id": owner.id, "admin": True,
            "certificate": (staging / "pool.pem").read_text(), "key": key,
        }
        write_json(staging / "owner.json", membership)
        staging.rename(directory)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    set_membership(membership)
    return membership


def restore_owner(directory=POOL_DIRECTORY):
    membership = json.loads((directory / "owner.json").read_text())
    set_membership(membership)
    return membership
