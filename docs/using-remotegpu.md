# Using RemoteGPU

Run the desktop app from this project folder.

```sh
./scripts/remotegpu-app
```

RemoteGPU uses 64-bit Linux and Python 3.10 or newer. The desktop app also
needs Tk for Python, commonly packaged as `python3-tk`. To add it to your
Linux apps menu, run `./scripts/remotegpu-control install-app`.

## Share GPUs with friends

1. On a computer that will stay online, open **Pool** and click **Create pool**.
   Enter an address your friends can reach, such as its Tailscale IP. The pool
   needs OpenSSL to create its certificate.
2. Click **Invite friend**. Your friend opens **Pool → Join with invite** and
   pastes the invite. Each invite works once and expires after one day.
3. On a computer with an NVIDIA GPU, open **Share**, click **Find GPUs**, and
   pick a GPU. Click **Share GPU** when you are ready to make it available.
4. On the computer running your program, open **Run**. Use **Auto** or choose
   a GPU. Pick a program and click **Run with GPU**.

A shared GPU stays assigned to one program until that program exits or its
connection closes. **Pause sharing** stops new sessions. **Stop sharing**
ends sharing and disconnects any active user. The pool tracks RemoteGPU
sessions. Pause sharing when you use the GPU for other work.

The pool runs on TCP port 48556 by default. Machines need a private network
path to the pool, such as Tailscale for friends on separate networks. GPU
workers connect out to the pool. They can keep the raw CUDA server on
loopback. Invite people you trust with your GPU. The owner can remove access
from the **Members** dialog.

## Connect directly

On the GPU computer, sign in normally and start one GPU server.

```sh
./scripts/remotegpu-control gpu-server
```

On your computer, use **Run → Use SSH login** and enter the login you would
use with `ssh`. Pick your program. For an interactive SSH login, use the
terminal command:

```sh
./scripts/remotegpu-control direct name@host -- python3 train.py
```

The original `./scripts/remotegpu` command continues to use RemoteGPU's
built-in CUDA engine over SSH.

## Choose a CUDA engine

- **Lupine CUDA** loads client libraries from pinned Lupine Docker images.
  It is the engine for the [CUDA workloads](cuda-workloads.md) below. Both
  computers need Docker for this setup. The sharing computer also needs
  the NVIDIA driver and NVIDIA Container Toolkit.
- **Built-in CUDA** uses the original RemoteGPU library. It needs GNU Make
  and a C++20 compiler and supports the CUDA Driver API subset in
  [cuda.h](../include/kernelrelay/cuda.h). Select the same engine on both sides.

The ordinary CUDA libraries and the program are installed on the computer
that runs the program. The shared computer runs the GPU commands over TCP.
The broader backend uses the upstream [Lupine](https://github.com/lupinemachines/lupine)
CUDA 13.3.1 release images. Lupine’s source is Apache-2.0. The images also
contain NVIDIA components under their own licenses.

## Terminal commands

Use `./scripts/remotegpu-control --help` for the full list. To use Auto or a
chosen pool GPU after joining:

```sh
./scripts/remotegpu-control list
./scripts/remotegpu-control run -- python3 train.py
./scripts/remotegpu-control run --device GPU_ID -- python3 train.py
```

The pool host can use `init --host ADDRESS --name NAME`, then `serve`.
Create an invite with `invite`, and send it privately. A friend can run
`join --name NAME --stdin`, paste the invite, and press Enter. Use
`gpus` to see local NVIDIA devices and `share --name NAME --device 0`
to offer one.
