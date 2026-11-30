import sys

from remotegpu.errors import RemoteGpuError


def main():
    try:
        import tkinter as tk
    except ImportError:
        print("RemoteGPU desktop needs Tk for Python. Install python3-tk.", file=sys.stderr)
        return 1

    from remotegpu.desktop.app import main as launch

    try:
        launch()
    except (tk.TclError, RemoteGpuError) as error:
        print(f"RemoteGPU desktop: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
