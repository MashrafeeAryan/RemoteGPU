<p align="center">
  <img src="assets/remotegpu.png" width="128" alt="RemoteGPU logo">
</p>

<h1 align="center">RemoteGPU</h1>

<p align="center">Run a program on your computer. Use the NVIDIA GPU in another one.</p>

## How it works

1. Your program asks a GPU to do some math. It uses the **CUDA Driver API**,
   NVIDIA’s set of commands for things like making space in GPU memory and
   running GPU code.
2. RemoteGPU sends those commands and any needed data to the **GPU server**
   using **TCP**, a way for computers to send messages over a network.
3. The server’s GPU does the math. Results stay in GPU memory until your
   program asks for a copy.

## Run the demo

You need two **64-bit Linux** computers. Both need GNU Make and a C++20
compiler. The GPU server needs an NVIDIA driver with CUDA 12.8 Driver API
support. You can build RemoteGPU without the CUDA toolkit.

**1. Get the code on both computers**

```sh
git clone https://github.com/MashrafeeAryan/RemoteGPU.git
cd RemoteGPU
make
```

**2. Start RemoteGPU on the computer with the NVIDIA GPU**

```sh
./build/kernelrelay-server --device 0 --port 48555
```

**3. Connect from your computer**

An **SSH tunnel** carries the connection to the GPU server and encrypts it
along the way. Replace `user@gpu-host` with the username and address you use
to sign in to the GPU computer. Leave this terminal open.

```sh
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
  -L 127.0.0.1:48555:127.0.0.1:48555 user@gpu-host
```

**4. Run the demo on your computer**

Open another terminal in the RemoteGPU folder.

```sh
./scripts/kernelrelay-run ./build/kernelrelay-benchmark
```

The demo adds two lists on the GPU, checks every answer, and shows how long
each step took.

<details>
<summary>Compare the speed with and without RemoteGPU</summary>

Run the same demo directly on the GPU computer. This uses the **native
driver**, NVIDIA’s own driver on that machine.

```sh
./build/kernelrelay-benchmark
```

Run one demo at a time and use GPU 0 for both. The printed **checksum** is a
single number made from all the answers. Check that it matches before
comparing the timings.

You can pass the GPU code file (PTX), the number of elements, and how many
times to run the GPU code. Use the same values for both runs. Smaller lists
show the cost of sending many commands. Larger lists show the cost of
sending more data.

```sh
./scripts/kernelrelay-run ./build/kernelrelay-benchmark examples/vector_add.ptx 1024 1000
./scripts/kernelrelay-run ./build/kernelrelay-benchmark examples/vector_add.ptx 4000000 100
```

</details>

<details>
<summary>CUDA support and connection settings</summary>

[Supported CUDA commands](include/kernelrelay/cuda.h) include finding the GPU,
making space in GPU memory, copying data, loading PTX, launching GPU functions
with `kernelParams`, using explicit streams, and waiting for work to finish.
A **kernel** is a function that runs on the GPU. A **stream** is a queue of GPU
work. A **CUDA context** holds a program’s GPU resources. Each connection can
have one active context. The driver must provide `cuFuncGetParamInfo`, which
tells RemoteGPU how to send a kernel’s inputs.

RemoteGPU assigns the whole GPU to one connection at a time. A second program gets
`CUDA_ERROR_NOT_READY` and can try again when the GPU is free. Closing the
connection frees the GPU resources for the next program. Use one server per
GPU on a trusted machine where you control access to local ports.

The server listens only on the GPU computer’s **loopback address**, which is
reachable from that computer. The SSH tunnel connects to it there. The
launcher connects to `127.0.0.1:48555` on your computer by default. To use a
different tunnel endpoint, set `KERNELRELAY_HOST` and `KERNELRELAY_PORT`.

PyTorch, the CUDA Runtime API, managed memory, asynchronous copies, and
per-thread default streams are outside the supported set.

</details>

<details>
<summary>Where to look in the code</summary>

| Folder | What it does |
| --- | --- |
| [`client/`](client/) | Runs beside your program and sends its CUDA commands. |
| [`server/`](server/) | Receives commands and runs them through NVIDIA’s driver. |
| [`protocol/`](protocol/) | Defines the messages both sides send over TCP. |
| [`examples/`](examples/) | Contains the list-adding GPU code and the demo. |

Each message starts with a 20-byte header that holds the protocol marker,
version, command number, CUDA status, and how much data follows.
Header numbers use **network byte order**, a standard order for the bytes
that make up numbers. GPU data keeps its original byte layout. A reply uses
the same command number as its request. Copies over 8 MiB use several requests.

When a program looks up a kernel, the server sends the size and position of
each input. The client uses that information to send the inputs when it runs
the kernel. Later kernels can reuse data already in GPU memory.

</details>
