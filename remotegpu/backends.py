from remotegpu.errors import RemoteGpuError

BUILTIN = "builtin"
COMPATIBLE = "lupine"
ENGINES = (COMPATIBLE, BUILTIN)
CUDA_VERSION = "13.3.1"
CLIENT_IMAGE = (
    "ghcr.io/lupinemachines/lupine-client"
    "@sha256:f1d3763a088b972167deb2ff6f12539b5d4ca03718d003d6802ebfa28dfbff66"
)
SERVER_IMAGE = (
    "ghcr.io/lupinemachines/lupine-server"
    "@sha256:d182a04f52337912e25fea7c80a29a33bf71516067108225bfafb931b111ca46"
)


def engine(value):
    if value not in ENGINES:
        raise RemoteGpuError("Select the Lupine or built-in CUDA engine.")
    return value
