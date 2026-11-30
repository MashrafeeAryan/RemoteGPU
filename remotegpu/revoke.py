from remotegpu.errors import PoolError


def revoke(members, member_id):
    if not isinstance(member_id, str):
        raise PoolError("member", "Pick a member to remove.")
    with members.db:
        updated = members.db.execute(
            "UPDATE members SET active=0 WHERE id=? AND active=1 AND admin=0",
            (member_id,),
        )
    if not updated.rowcount:
        raise PoolError("member", "This member cannot be removed.")
