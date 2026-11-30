import argparse
import asyncio
import subprocess
import sys

from remotegpu.cli_devices import device_commands
from remotegpu.cli_pool import pool_commands
from remotegpu.cli_run import run_commands
from remotegpu.client_library import prepare_client
from remotegpu.desktop.install import desktop_entry
from remotegpu.errors import RemoteGpuError


def parser():
    result = argparse.ArgumentParser(
        prog="remotegpu-control", description="Share or use an NVIDIA GPU over the network.",
    )
    commands = result.add_subparsers(required=True)
    pool_commands(commands)
    device_commands(commands)
    run_commands(commands)
    commands.add_parser("setup-client", help="Install the pinned Lupine client library").set_defaults(
        action=lambda _: print(prepare_client()),
    )
    commands.add_parser("install-app", help="Add RemoteGPU to the Linux applications menu").set_defaults(
        action=lambda _: print(desktop_entry()),
    )
    return result


def main(arguments=None):
    args = parser().parse_args(arguments)
    try:
        return args.action(args)
    except KeyboardInterrupt:
        return 130
    except asyncio.CancelledError:
        return 143
    except (RemoteGpuError, EOFError, asyncio.TimeoutError, OSError) as error:
        print(f"RemoteGPU: {error}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as error:
        print(f"RemoteGPU: {error.cmd[0]} exited with status {error.returncode}.", file=sys.stderr)
        return error.returncode or 1


if __name__ == "__main__":
    sys.exit(main())
