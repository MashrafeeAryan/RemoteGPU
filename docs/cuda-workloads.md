# CUDA workloads

Run these from the computer where your program lives. Select **Lupine CUDA**
when sharing a GPU and running a program. Use a Python environment that
contains each workload's dependencies.

These examples exercise four kinds of CUDA compute. Their end-to-end
compatibility with RemoteGPU still needs to be checked on a real GPU.

## Math with CuPy

Install `workloads/cupy-requirements.txt` with pip. The script uses CuPy for
matrix multiplication and a Fourier transform through cuBLAS and cuFFT.

```sh
./scripts/remotegpu-control run -- python3 workloads/cupy_math.py
```

## Images with NPP

Install the CUDA toolkit with NVIDIA NPP on your computer. Build the image
program and make a grayscale input.

```sh
make -C workloads
python3 workloads/make_image.py input.pgm
./scripts/remotegpu-control run -- ./build/workloads/npp-image input.pgm output.pgm 256 256
```

The output is a resized, blurred grayscale image.

## Tables with RAPIDS cuDF

Install `workloads/cudf-requirements.txt` with pip. This workload filters
orders, joins them to customer data, and groups totals by region.

```sh
./scripts/remotegpu-control run -- python3 workloads/cudf_tables.py
```

## PyTorch training and inference

Install `workloads/pytorch-requirements.txt` with pip. The script trains a
model using forward passes, backward passes, and optimizer updates. It
prints the loss and runs inference at the end.

```sh
./scripts/remotegpu-control run -- python3 workloads/pytorch_training.py
```

Use the desktop app for the same commands. You can also substitute
`direct name@host` for `run` to choose a GPU computer yourself.
