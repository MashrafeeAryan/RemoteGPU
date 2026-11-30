from remotegpu.errors import RemoteGpuError


def ssh_target(value):
    invalid = (
        not isinstance(value, str)
        or not value
        or len(value) > 256
        or value.startswith("-")
        or any(not character.isprintable() or character.isspace() for character in value)
    )
    if invalid:
        raise RemoteGpuError("Enter an SSH login, SSH URL, or SSH alias.")
    return value
