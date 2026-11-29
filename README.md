<p align="center">
  <img src="assets/remotegpu.png" width="128" alt="RemoteGPU logo">
</p>

<h1 align="center">RemoteGPU</h1>

<p align="center">Run a program on your computer. Use the NVIDIA GPU in another one.</p>

Your program runs on your computer. RemoteGPU sends its **CUDA** commands
and data over a **TCP** network connection. The NVIDIA GPU does the math.

## Run your CUDA program

### 1. Sign in to the GPU computer

Replace `name@host` with the SSH login from your GPU provider or your saved
SSH alias.

```sh
ssh name@host
```

### 2. Start the server on the GPU computer

```sh
git clone https://github.com/MashrafeeAryan/RemoteGPU.git
cd RemoteGPU
make && ./build/kernelrelay-server
```

Leave this terminal open.

### 3. Run your program from your computer

Open a second terminal on your computer. Use the same SSH login and the path
to your CUDA program.

```sh
git clone https://github.com/MashrafeeAryan/RemoteGPU.git
cd RemoteGPU
./scripts/remotegpu name@host /path/to/your-cuda-program
```

RemoteGPU closes the SSH connection when your program exits.

<details>
<summary>Run the included benchmark</summary>

On your computer, build and run the benchmark through RemoteGPU:

```sh
make build/kernelrelay-benchmark
./scripts/remotegpu name@host ./build/kernelrelay-benchmark
```

For comparison, run the same benchmark directly on the GPU computer:

```sh
./build/kernelrelay-benchmark
```

Use GPU 0 for both runs. The benchmark checks every answer and prints a
checksum and timings for data transfer and GPU work.

You can pass a GPU code file (PTX), the list size, and the number of runs.
Smaller lists show the cost of sending commands. Larger lists show the cost
of sending data. Use the same values when you run the benchmark directly on
the GPU computer.

```sh
./scripts/remotegpu name@host ./build/kernelrelay-benchmark examples/vector_add.ptx 1024 1000
./scripts/remotegpu name@host ./build/kernelrelay-benchmark examples/vector_add.ptx 4000000 100
```

</details>

<details>
<summary>CUDA support and connection settings</summary>

Both computers need 64-bit Linux, GNU Make, and a C++20 compiler. The server
needs an NVIDIA GPU and a driver that supports the CUDA 12.8 Driver API.
Building RemoteGPU requires no CUDA toolkit.

SSH encrypts the connection between the two computers. For a custom SSH
port, use a saved SSH alias or enter the full SSH URL.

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
| [`examples/`](examples/) | Contains the GPU code and benchmark. |

Each message starts with a 20-byte header that holds the protocol marker,
version, command number, CUDA status, and how much data follows.
Header numbers use **network byte order**, a standard order for the bytes
that make up numbers. GPU data keeps its original byte layout. A reply uses
the same command number as its request. Copies over 8 MiB use several requests.

When a program looks up a kernel, the server sends the size and position of
each input. The client uses that information to send the inputs when it runs
the kernel. Later kernels can reuse data already in GPU memory.

</details>
