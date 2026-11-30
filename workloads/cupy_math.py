import argparse

import cupy as cp


def main():
    parser = argparse.ArgumentParser(description="Multiply matrices and transform a signal on CUDA.")
    parser.add_argument("--size", type=int, default=512)
    args = parser.parse_args()
    if args.size < 1:
        parser.error("--size must be positive")

    values = cp.arange(args.size * args.size, dtype=cp.float32).reshape(args.size, args.size)
    values /= args.size * args.size
    product = values @ values.T
    spectrum = cp.fft.rfft(values[0])
    print("Matrix product shape:", product.shape)
    print("Matrix sample:", float(product[0, 0].get()))
    print("FFT sample:", complex(spectrum[0].get()))


if __name__ == "__main__":
    main()
