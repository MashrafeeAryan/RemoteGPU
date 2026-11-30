from contextlib import asynccontextmanager

from remotegpu.connection import connect
from remotegpu.invites import decode_invite
from remotegpu.keepalive import enable_keepalive
from remotegpu.protocol import receive, require_ok, send
from remotegpu.relay import close
from remotegpu.settings import set_membership


@asynccontextmanager
async def open_request(profile, operation, **fields):
    peer = await connect(profile["host"], profile["port"], profile["certificate"])
    reader, writer = peer
    try:
        enable_keepalive(writer)
        await send(writer, {"operation": operation, "key": profile.get("key"), **fields})
        response = require_ok(await receive(reader))
        yield peer, response
    finally:
        await close(writer)


async def request(profile, operation, **fields):
    async with open_request(profile, operation, **fields) as (_, response):
        return response


async def join_pool(text, name):
    invite = decode_invite(text.strip())
    response = await request(invite, "join", ticket=invite["ticket"], name=name)
    profile = {
        "host": invite["host"], "port": invite["port"], "certificate": invite["certificate"],
        **response["member"], "key": response["key"],
    }
    set_membership(profile)
    return profile
