import subprocess

from remotegpu.errors import RemoteGpuError


def docker(*arguments, quiet=False):
    try:
        run = subprocess.run(
            ["docker", *arguments], text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE if quiet else None,
        )
    except FileNotFoundError as error:
        raise RemoteGpuError("Install Docker to use the Lupine CUDA engine.") from error
    if run.returncode:
        detail = run.stderr.strip() if run.stderr else ""
        raise RemoteGpuError(detail or f"Docker {arguments[0]} failed.")
    return run.stdout.strip()


def ensure_image(image):
    try:
        docker("image", "inspect", image, quiet=True)
    except RemoteGpuError:
        print("Getting the CUDA engine from its pinned Docker image.", flush=True)
        docker("pull", image)
