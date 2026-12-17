"""The bare ground of Berlin every metre (ATKIS DGM1 of the State of Berlin), one GeoTIFF per square of 2 km.

The tiles are named after their south-west corner in kilometres of UTM zone 33 (EPSG:25833). The state publishes them
for its own area and about 250 metres beyond, so the corners of the city's square in Brandenburg have none.
"""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "dgm1-berlin-2025"
CRS = "EPSG:25833"
STEP = 1
_BASE = "https://gdi.berlin.de/data/el_dgm/atom"
# The tiles that the state publishes inside the city's square: for each column of tiles, kilometres east, the first and
# the last row, kilometres north. One tile in Brandenburg is missing.
_ROWS = {376: (5806, 5830), 378: (5808, 5832), **{e: (5806, 5832) for e in range(380, 402, 2)}, 402: (5806, 5826), 404: (5806, 5824)}
TILES = [(e, n) for e, (first, last) in _ROWS.items() for n in range(first, last + 1, 2) if (e, n) != (400, 5830)]


def name(east: int, north: int) -> str:
    return f"dgm1_33_{east}_{north}_2_be_2025.tif"


DOWNLOADS = [Download(name(e, n), f"{_BASE}/{name(e, n)}", None) for e, n in TILES]
