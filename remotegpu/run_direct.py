import asyncio

from remotegpu.launch_environment import environment_for, prepare_application
from remotegpu.run_program import run_program
from remotegpu.ssh_tunnel import ssh_tunnel


async def run_direct(engine, destination, remote_port, command, cwd=None):
    libraries = await asyncio.to_thread(prepare_application, engine)
    with ssh_tunnel(destination, remote_port) as port:
        environment = environment_for(engine, libraries, "127.0.0.1", port)
        return await run_program(command, environment, cwd=cwd)
