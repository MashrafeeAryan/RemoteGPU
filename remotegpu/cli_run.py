import argparse

from remotegpu.async_command import run_async
from remotegpu.cli_devices import engine_option
from remotegpu.cli_types import network_port, seconds, whole_number
from remotegpu.errors import RemoteGpuError
from remotegpu.paths import DEFAULT_GPU_PORT
from remotegpu.run_direct import run_direct
from remotegpu.run_from_pool import run_from_pool
from remotegpu.settings import get_membership, save_direct_target


def command_words(args):
    command = args.program[1:] if args.program[:1] == ["--"] else args.program
    if not command:
        raise RemoteGpuError("Enter the program to run after --.")
    return command


def pooled(args):
    return run_async(run_from_pool(
        get_membership(), args.engine, args.device, args.memory, args.wait,
        command_words(args), args.cwd,
    ))


def direct(args):
    command = command_words(args)
    if args.save:
        save_direct_target(args.destination)
    return run_async(run_direct(args.engine, args.destination, args.port, command, args.cwd))


def run_commands(commands):
    pool = commands.add_parser("run", help="Run a local program on a GPU from the pool")
    engine_option(pool)
    pool.add_argument("--device", help="GPU ID from the list command; default is automatic")
    pool.add_argument("--memory", type=whole_number, default=0, help="Minimum GPU memory in MiB")
    pool.add_argument("--wait", type=seconds, default=60, help="Seconds to wait for a free GPU")
    pool.add_argument("--cwd", help="Run the program from this folder")
    pool.add_argument("program", nargs=argparse.REMAINDER, metavar="-- PROGRAM [ARGS...]")
    pool.set_defaults(action=pooled)

    selected = commands.add_parser("direct", help="Run a local program using a GPU over SSH")
    engine_option(selected)
    selected.add_argument("--port", type=network_port, default=DEFAULT_GPU_PORT)
    selected.add_argument("--save", action="store_true", help="Save this SSH login for the desktop app")
    selected.add_argument("--cwd", help="Run the program from this folder")
    selected.add_argument("destination", help="SSH login, URI, or alias")
    selected.add_argument("program", nargs=argparse.REMAINDER, metavar="-- PROGRAM [ARGS...]")
    selected.set_defaults(action=direct)
