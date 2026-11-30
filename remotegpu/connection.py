import asyncio
import ssl

from remotegpu.errors import PoolError
from remotegpu.inputs import host, port
from remotegpu.protocol import CONTROL_LIMIT, CONTROL_TIMEOUT
from remotegpu.security import client_tls


async def connect(address, number, certificate):
    address, number = host(address), port(number)
    try:
        return await asyncio.wait_for(
            asyncio.open_connection(
                address, number, ssl=client_tls(certificate), limit=CONTROL_LIMIT,
            ),
            CONTROL_TIMEOUT,
        )
    except ssl.SSLCertVerificationError as error:
        raise PoolError("certificate", "The pool certificate did not match the invite.") from error
    except (asyncio.TimeoutError, OSError) as error:
        raise PoolError("offline", f"Could not reach the pool at {address}:{number}.") from error
