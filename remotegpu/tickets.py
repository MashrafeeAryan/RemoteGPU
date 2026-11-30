import time

from remotegpu.errors import PoolError
from remotegpu.inputs import display_name
from remotegpu.invites import valid_token
from remotegpu.members import digest, new_token

INVITE_LIFETIME = 24 * 60 * 60


def issue(members):
    ticket = new_token()
    now = int(time.time())
    with members.db:
        members.db.execute("DELETE FROM invites WHERE expires <= ?", (now,))
        members.db.execute(
            "INSERT INTO invites VALUES (?, ?)", (digest(ticket), now + INVITE_LIFETIME)
        )
    return ticket


def redeem(members, ticket, name):
    name = display_name(name)
    if not valid_token(ticket):
        raise PoolError("invite", "This invite is invalid, expired, or already used.")
    with members.db:
        removed = members.db.execute(
            "DELETE FROM invites WHERE ticket_hash=? AND expires>?",
            (digest(ticket), int(time.time())),
        )
        if removed.rowcount != 1:
            raise PoolError("invite", "This invite is invalid, expired, or already used.")
        return members.add_member(name)
