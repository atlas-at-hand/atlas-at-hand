"""python3 heavy.py <command...>: runs a command once no other command started this way is running.

For deriving, test runs and pictures, when several cities are built at once on a computer with little memory.
Needs macOS or Linux.
"""

import fcntl
import subprocess
import sys
import tempfile
import time
from pathlib import Path

with (Path(tempfile.gettempdir()) / "atlas-heavy.lock").open("w") as lock:
    start = time.monotonic()
    fcntl.flock(lock, fcntl.LOCK_EX)
    print(f"[waited {time.monotonic() - start:.0f} s]", flush=True)
    sys.exit(subprocess.call(sys.argv[1:]))
