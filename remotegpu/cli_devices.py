import asyncio

from remotegpu.async_command import run_async
from remotegpu.backends import COMPATIBLE, ENGINES
from remotegpu.cli_types import gpu_number, network_port
from remotegpu.gpu_server import gpu_server
from remotegpu.gpu_runtime import supervise
from remotegpu.inputs import display_name
from remotegpu.inventory import choose_device, discover
from remotegpu.paths import DEFAULT_GPU_PORT
from remotegpu.pool_client import request
from remotegpu.settings import get_membership
from remotegpu.shared_backend import shared_backend
from remotegpu.worker import share


def display_devices(_):
    for gpu in discover():
        print(f"{gpu.index}  {gpu.model}  {gpu.memory_mib} MiB")


def display_pool(_):
    response = run_async(request(get_membership(), "list"))
    for item in response["gpus"]:
        gpu = item["gpu"]
        print(f"{item['id']}  {item['name']}  {gpu['model']}  "
              f"{gpu['memory_mib']} MiB  {item['status']}  {item['engine']}")


def change(args):
    run_async(request(get_membership(), "sharing", device=args.device, paused=args.paused))
    print("Sharing paused." if args.paused else "Sharing resumed.")


def start_gpu(args):
    gpu = choose_device(args.device)
    with gpu_server(args.engine, gpu, args.port) as endpoint:
        print(f"{gpu.model} is accepting {args.engine} connections on 127.0.0.1:{endpoint.port}.",
              flush=True)
        run_async(supervise(lambda: endpoint, keep_running()))


async def keep_running():
    await asyncio.Event().wait()


def publish(args):
    profile = get_membership()
    name = display_name(args.name)
    gpu = choose_device(args.device)
    with shared_backend(args.engine, gpu) as backend:
        run_async(supervise(backend.current, share(profile, name, args.engine, gpu, backend)))


def engine_option(command):
    command.add_argument("--engine", choices=ENGINES, default=COMPATIBLE)


def device_commands(commands):
    commands.add_parser("gpus", help="List NVIDIA GPUs on this computer").set_defaults(
        action=display_devices,
    )
    commands.add_parser("list", help="Show GPUs and their status in the pool").set_defaults(
        action=display_pool,
    )

    server = commands.add_parser("gpu-server", help="Start one GPU for direct connections")
    engine_option(server)
    server.add_argument("--device", type=gpu_number, default=0)
    server.add_argument("--port", type=network_port, default=DEFAULT_GPU_PORT)
    server.set_defaults(action=start_gpu)

    worker = commands.add_parser("share", help="Share a GPU in your private pool")
    engine_option(worker)
    worker.add_argument("--name", required=True, help="Name friends will see")
    worker.add_argument("--device", type=gpu_number, default=0)
    worker.set_defaults(action=publish)

    for name, paused in (("pause", True), ("resume", False)):
        entry = commands.add_parser(name, help=f"{name.capitalize()} sharing a pool GPU")
        entry.add_argument("device", help="GPU ID from the list command")
        entry.set_defaults(action=change, paused=paused)
