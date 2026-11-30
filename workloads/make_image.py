import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Create a grayscale PGM image.")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    size = 128
    pixels = bytes(
        220 if (x // 16 + y // 16) % 2 else 35
        for y in range(size) for x in range(size)
    )
    args.output.write_bytes(f"P5\n{size} {size}\n255\n".encode() + pixels)


if __name__ == "__main__":
    main()
