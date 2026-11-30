import os
from pathlib import Path

from remotegpu.paths import PROJECT
from remotegpu.private_files import write_private


def quoted_command(path):
    characters = '\\`"$'
    escaped = "".join(("\\" + char) if char in characters else char for char in str(path))
    return '"' + escaped.replace("%", "%%").replace("\\", "\\\\") + '"'


def desktop_entry():
    folder = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    entry = folder / "applications" / "remotegpu.desktop"
    launcher = quoted_command(PROJECT / "scripts" / "remotegpu-app")
    icon = str(PROJECT / "assets" / "remotegpu.png").replace("\\", "\\\\")
    contents = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=RemoteGPU\n"
        f"Exec={launcher}\n"
        f"Icon={icon}\n"
        "Terminal=false\n"
        "Categories=Development;Utility;\n"
    )
    write_private(entry, contents.encode())
    return entry
