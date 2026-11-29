# KernelRelay

KernelRelay runs CUDA Driver API calls on an NVIDIA GPU in another machine. The
application runs on a Linux client. The GPU server loads NVIDIA's driver and
executes the CUDA calls it receives over TCP.

## Build

Run `make` from the project directory on both machines. The build needs GNU Make
and a C++20 compiler. The client and server are 64-bit Linux programs. The server
needs an NVIDIA GPU and a driver that exposes the CUDA 12.8 Driver API, including
`cuFuncGetParamInfo`. The CUDA toolkit is optional for building KernelRelay.

## Run on two machines

On the GPU machine, start the worker:

```sh
make
./build/kernelrelay-server --device 0 --port 48555
```

The server listens on the GPU machine's loopback interface. On the client,
open an SSH tunnel and keep it running:

```sh
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
  -L 127.0.0.1:48555:127.0.0.1:48555 user@gpu-host
```

In another terminal on the client:

```sh
make
./scripts/kernelrelay-run ./build/kernelrelay-benchmark
```

The launcher sets the CUDA library search path for the application. The client
uses `127.0.0.1:48555` by default. Set `KERNELRELAY_HOST` and `KERNELRELAY_PORT`
to use a different tunnel endpoint.

Use a GPU host where you control who can access local TCP ports. SSH protects
traffic between the two machines. A process that can reach the server's
loopback port can request access, so keep one server per GPU on a trusted host.
A session reserves that GPU within KernelRelay until its connection closes.
A second client receives `CUDA_ERROR_NOT_READY` and can retry later.

## Compare with the native driver

On the GPU machine, run the same benchmark binary directly, outside the
KernelRelay launch script and with the NVIDIA driver on the library search path:

```sh
./build/kernelrelay-benchmark
```

Use GPU 0 for both runs and run each benchmark on its own. The benchmark
checks every output against the expected CPU result. Compare the checksum,
then compare upload, repeated launch and synchronization, and download times.
The remote run measures the complete TCP and SSH path.

To compare workloads of different sizes, pass the PTX file, the number of
elements, and the number of kernel launches:

```sh
./scripts/kernelrelay-run ./build/kernelrelay-benchmark examples/vector_add.ptx 1024 1000
./scripts/kernelrelay-run ./build/kernelrelay-benchmark examples/vector_add.ptx 4000000 100
```

Use the same arguments for the native runs. The first command emphasizes
launch overhead. The second also exercises multi-frame memory transfers.

## Supported CUDA calls

[`include/kernelrelay/cuda.h`](include/kernelrelay/cuda.h) lists the supported
entry points. They cover device discovery, one live context per connection,
GPU memory allocation and copies, PTX modules, kernel launches through
`kernelParams`, explicit streams, and synchronization. The client exposes the
assigned GPU as device 0. Driver API programs can link to that header and select
the native or remote library at startup.

The supported path is direct Driver API calls using 64-bit Linux binaries and
PTX kernel modules. CUDA Runtime, PyTorch, managed memory, asynchronous memory
copies, and per-thread default streams are outside this interface. A lost
connection ends the session, and outstanding GPU state is discarded.

## Source layout

- [`client/`](client/) exports CUDA symbols, tracks handles, and sends requests.
- [`server/`](server/) owns the CUDA context and runs requests on one worker thread.
- [`protocol/`](protocol/) encodes messages and reads and writes TCP frames.
- [`examples/`](examples/) contains the PTX kernel and native-versus-remote benchmark.

Each TCP frame has a 20-byte header with the protocol marker, version, operation,
CUDA status, and payload size. Header fields and protocol integers use network
byte order. CUDA data and kernel arguments keep their original byte layout.
Requests and replies use the same operation number. Host memory copies larger
than 8 MiB are split into several requests.

When a program first looks up a kernel, the server returns the size and offset
of each argument. The client uses that information to send the arguments for
later launches. GPU memory stays on the server between requests, so launching
another kernel can reuse an existing allocation without re-uploading it.
