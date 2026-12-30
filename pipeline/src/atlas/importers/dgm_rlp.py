"""The bare ground around Trier every metre (DGM1 of Rhineland-Palatinate), one GeoTIFF per square of 1 km.

The tiles are named after their south-west corner in kilometres of UTM zone 32 (EPSG:25832). The state publishes its own
land with the shared waters of the Mosel and the Sauer, so the squares inside Luxembourg have none.
"""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "dgm1-rheinland-pfalz-2025"
CRS = "EPSG:25832"
SIDE = 1000
_BASE = "https://geobasis-rlp.de/data/dgm1/current/tif"
# The rows of 1 km that the city's square needs, and those in Luxembourg that the state does not have, for each column.
_COLUMNS, _ROWS = range(316, 344), range(5500, 5528)
_ABROAD = {316: range(5508, 5520), 317: range(5508, 5520), 318: range(5509, 5521), 319: (5512, *range(5515, 5520)), 320: (5515,)}
TILES = [(e, n) for e in _COLUMNS for n in _ROWS if n not in _ABROAD.get(e, ())]


def name(east: int, north: int) -> str:
    return f"dgm1_32_{east}_{north}_1_rp_2025.tif"


DOWNLOADS = [Download(name(e, n), f"{_BASE}/{name(e, n)}", None) for e, n in TILES]
