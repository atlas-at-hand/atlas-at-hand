"""uv run python derive_city.py <city> [release]: derives one city and nothing else, and says how long it took.

Every 2 minutes it prints where the code is, which finds a slow step. The catalogue is left as it is, so run
`atlas derive <city>` once at the end.
"""

import faulthandler
import sys
import time

from atlas import derive
from atlas.paths import data_dir
from atlas.sources import get_source

city, release = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "dev"
faulthandler.dump_traceback_later(120, repeat=True)
start = time.monotonic()
derive.DERIVATIONS[city]["city"](get_source(city), None, data_dir(), release)
print(f"{time.monotonic() - start:.0f} seconds")
