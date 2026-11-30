import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "remotegpu"
DATA = Path(os.environ.get("REMOTEGPU_HOME", DATA)).expanduser().resolve()
PROFILE_FILE = DATA / "profile.json"
POOL_DIRECTORY = DATA / "pool"
CLIENT_LIBRARY = DATA / "client"
DEFAULT_POOL_PORT = 48556
DEFAULT_GPU_PORT = 48555
