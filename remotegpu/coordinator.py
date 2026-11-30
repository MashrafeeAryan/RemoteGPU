import asyncio
import logging
from contextlib import suppress

from remotegpu.catalog import Catalog
from remotegpu.errors import PoolError, RemoteGpuError
from remotegpu.keepalive import enable_keepalive
from remotegpu.locks import take_lock
from remotegpu.member_requests import join, manage
from remotegpu.members import Members
from remotegpu.pool_state import PoolState
from remotegpu.protocol import CONTROL_LIMIT, CONTROL_TIMEOUT, receive, send
from remotegpu.relay import close
from remotegpu.run_requests import bridge, reserve
from remotegpu.security import server_tls
from remotegpu.worker_requests import change_sharing, register

LOG = logging.getLogger(__name__)


async def handle_request(config, state, reader, writer):
    try:
        enable_keepalive(writer)
        message = await receive(reader)
        operation = message.get("operation")
        if operation == "join":
            await join(state, message, writer)
            return

        member = state.members.authenticate(message.get("key"))
        if member is None:
            raise PoolError("auth", "Your pool membership is missing or has been revoked.")

        if operation == "list":
            await send(writer, {"status": "ok", "gpus": state.listings()})
        elif operation in ("invite", "members", "revoke"):
            await manage(state, config, member, operation, message, writer)
        elif operation == "register":
            await register(state, member, message, reader, writer)
        elif operation == "sharing":
            await change_sharing(state, member, message.get("device"), message.get("paused"))
            await send(writer, {"status": "ok"})
        elif operation == "reserve":
            await reserve(state, member, message, reader, writer)
        elif operation == "bridge":
            await bridge(state, member, message, reader, writer)
        elif operation == "attach":
            await state.routes.attach(member, message.get("ticket"), (reader, writer))
        else:
            raise PoolError("protocol", "Unknown pool operation.")
    except RemoteGpuError as error:
        with suppress(OSError, asyncio.TimeoutError):
            await send(writer, {"status": "error", "code": getattr(error, "code", "invalid"),
                                "error": str(error)})
    except (EOFError, asyncio.TimeoutError, OSError):
        pass
    except Exception:
        LOG.exception("Could not handle a pool connection")
        with suppress(OSError, asyncio.TimeoutError):
            await send(writer, {"status": "error", "code": "server", "error": "Pool service error."})
    finally:
        await close(writer)


async def serve(config, bind):
    with take_lock(config.directory / "service.lock"):
        members = Members(config.members)
        tasks = set()
        try:
            state = PoolState(members, Catalog(config.directory / "gpus.json"))

            def connected(reader, writer):
                task = asyncio.create_task(handle_request(config, state, reader, writer))
                tasks.add(task)
                task.add_done_callback(tasks.discard)

            server = await asyncio.start_server(
                connected, bind, config.port, ssl=server_tls(config.certificate, config.key),
                limit=CONTROL_LIMIT, ssl_handshake_timeout=CONTROL_TIMEOUT,
            )
            async with server:
                print(f"Pool ready at {config.address}:{config.port}", flush=True)
                await server.serve_forever()
        finally:
            for task in tuple(tasks):
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            members.db.close()
