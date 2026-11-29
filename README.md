<p align="center">
  <img src="assets/remotegpu.png" width="128" alt="RemoteGPU logo">
</p>

<h1 align="center">RemoteGPU</h1>

<p align="center">Run your program on one computer and use an NVIDIA GPU on another.</p>

The Linux client forwards CUDA Driver API calls over TCP.

## Quick start

Clone this repo on two 64-bit Linux machines with GNU Make and a C++20
compiler. The GPU machine needs an NVIDIA driver with CUDA 12.8 Driver API
support. Building RemoteGPU requires no CUDA toolkit.

**1. Start the server on the GPU machine**

```sh
make
./build/kernelrelay-server --device 0 --port 48555
```

**2. Open an SSH tunnel on the client**

```sh
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
  -L 127.0.0.1:48555:127.0.0.1:48555 user@gpu-host
```

**3. Run the demo in another client terminal**

```sh
make
./scripts/kernelrelay-run ./build/kernelrelay-benchmark
```

The demo checks the result of adding two arrays on the remote GPU. It reports
setup, upload, kernel launch, and download times.

<details>
<summary>Compare local and remote performance</summary>

Run the same binary directly on the GPU machine with NVIDIA’s driver on the
library search path:

```sh
./build/kernelrelay-benchmark
```

Use GPU 0 for both runs. Run the benchmarks separately. Check that their
checksums match, then compare the timings. The remote run includes the TCP
and SSH overhead.

The demo accepts a PTX file, an element count, and a kernel launch count.
Use the same arguments for the native run.

```sh
./scripts/kernelrelay-run ./build/kernelrelay-benchmark examples/vector_add.ptx 1024 1000
./scripts/kernelrelay-run ./build/kernelrelay-benchmark examples/vector_add.ptx 4000000 100
```

The smaller input emphasizes launch overhead. The larger one exercises
multi-frame memory transfers.

</details>

<details>
<summary>CUDA support and connection settings</summary>

The [CUDA header](include/kernelrelay/cuda.h) lists the supported Driver API
calls. They cover device discovery, GPU memory and copies, PTX modules,
kernel launches through `kernelParams`, explicit streams, and synchronization.
The program sees the assigned GPU as device 0 and can use one live CUDA context
per connection. CUDA Runtime, PyTorch, managed memory, asynchronous copies,
and per-thread default streams are outside this interface.

The server listens on loopback. Use one server per GPU on a trusted host where
you control access to local TCP ports. A session reserves a whole GPU until the
connection closes. A second client receives `CUDA_ERROR_NOT_READY` and can
retry after the first session ends. A lost connection discards the session’s
GPU state.

The launcher selects the RemoteGPU client library. It connects to
`127.0.0.1:48555` by default. Use `KERNELRELAY_HOST` and `KERNELRELAY_PORT`
to select a different tunnel endpoint. The GPU driver must expose
`cuFuncGetParamInfo`.

</details>

<details>
<summary>Source layout and protocol</summary>

- [Client](client/) exports CUDA symbols and forwards calls.
- [Server](server/) owns the CUDA context and executes requests.
- [Protocol](protocol/) encodes messages and handles TCP I/O.
- [Examples](examples/) contains the PTX kernel and benchmark.

Each frame has a 20-byte header with the marker, version, operation, CUDA
status, and payload size. Protocol integers use network byte order. CUDA data
and arguments retain their byte layout. Replies use the request’s operation
number. Copies larger than 8 MiB are split into several requests.

On kernel lookup, the server returns the size and offset of each argument.
The client uses this layout for later launches. GPU memory stays on the server
between requests, so subsequent launches can reuse it.

</details>
