from dataclasses import asdict

from remotegpu.errors import PoolError
from remotegpu.invites import encode_invite
from remotegpu.protocol import send
from remotegpu.revoke import revoke
from remotegpu.tickets import issue, redeem


async def join(state, message, writer):
    member, key = redeem(state.members, message.get("ticket"), message.get("name"))
    await send(writer, {"status": "ok", "member": asdict(member), "key": key})


async def manage(state, config, member, operation, message, writer):
    if not member.admin:
        raise PoolError("owner", "Only the pool owner can manage invites and members.")
    if operation == "invite":
        ticket = issue(state.members)
        invite = encode_invite(config.address, config.port, config.certificate.read_text(), ticket)
        await send(writer, {"status": "ok", "invite": invite})
    elif operation == "members":
        await send(writer, {
            "status": "ok", "members": [asdict(person) for person in state.members.active()],
        })
    else:
        identity = message.get("member")
        revoke(state.members, identity)
        await state.remove_member(identity)
        await send(writer, {"status": "ok"})
