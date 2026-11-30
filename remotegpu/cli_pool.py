import argparse
import sys

from remotegpu.async_command import run_async
from remotegpu.cli_types import network_port
from remotegpu.coordinator import serve
from remotegpu.inputs import host
from remotegpu.paths import DEFAULT_POOL_PORT
from remotegpu.pool_client import join_pool, request
from remotegpu.pool_config import PoolConfig
from remotegpu.pool_setup import initialize, restore_owner
from remotegpu.settings import get_membership


def init(args):
    profile = initialize(args.host, args.port, args.name)
    print(f"Created a private pool at {profile['host']}:{profile['port']}.")
    print("Start it with: remotegpu-control serve")


def start(args):
    config = PoolConfig.load()
    return run_async(serve(config, host(args.bind) if args.bind else config.address))


def join(args):
    invitation = sys.stdin.readline().strip() if args.stdin else args.invitation
    profile = run_async(join_pool(invitation, args.name))
    print(f"Joined {profile['host']} as {profile['name']}.")


def info(args):
    profile = get_membership()
    response = run_async(request(profile, args.operation, **args.fields()))
    args.display(response)


def pool_commands(commands):
    create = commands.add_parser("init", help="Create a private GPU pool")
    create.add_argument("--host", required=True, help="Address your friends can reach")
    create.add_argument("--name", required=True, help="Your name in the pool")
    create.add_argument("--port", type=network_port, default=DEFAULT_POOL_PORT)
    create.set_defaults(action=init)

    server = commands.add_parser("serve", help="Start the pool coordinator")
    server.add_argument("--bind", help="Listen on this address instead of the advertised address")
    server.set_defaults(action=start)

    enrollment = commands.add_parser("join", help="Join an existing pool")
    enrollment.add_argument("--name", required=True)
    source = enrollment.add_mutually_exclusive_group(required=True)
    source.add_argument("--invitation", help=argparse.SUPPRESS)
    source.add_argument("--stdin", action="store_true", help="Read the private invite from stdin")
    enrollment.set_defaults(action=join)

    owner = commands.add_parser("owner", help="Restore this computer's pool owner login")
    owner.set_defaults(action=lambda _: print(f"Restored {restore_owner()['name']}."))

    invite = commands.add_parser("invite", help="Create a private one-use invite")
    invite.set_defaults(action=info, operation="invite", fields=dict,
                        display=lambda response: print(response["invite"]))

    members = commands.add_parser("members", help="List people who can use the pool")
    members.set_defaults(action=info, operation="members", fields=dict, display=show_members)

    removal = commands.add_parser("revoke", help="Remove a member's access")
    removal.add_argument("member")
    removal.set_defaults(action=revoke_user)


def show_members(response):
    for member in response["members"]:
        role = " (owner)" if member["admin"] else ""
        print(f"{member['id']}  {member['name']}{role}")


def revoke_user(args):
    run_async(request(get_membership(), "revoke", member=args.member))
    print("Member removed.")
