import argparse
import math

from remotegpu.errors import RemoteGpuError
from remotegpu.inputs import device_index, port


def whole_number(value):
    try:
        result = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Enter a whole number.") from error
    if result < 0:
        raise argparse.ArgumentTypeError("Enter zero or a positive number.")
    return result


def network_port(value):
    try:
        return port(whole_number(value))
    except RemoteGpuError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def gpu_number(value):
    try:
        return device_index(whole_number(value))
    except RemoteGpuError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def seconds(value):
    try:
        result = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Enter a waiting time in seconds.") from error
    if not math.isfinite(result) or result < 0:
        raise argparse.ArgumentTypeError("Enter zero or a positive number of seconds.")
    return result
