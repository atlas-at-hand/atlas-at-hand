"""Every building of Paris and the towns around it with its age and height (Apur, Emprise batie)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import shapely

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "apur-emprise-batie-2025"
_BASE = "https://carto2.apur.org/apur/rest/services/OPENDATA"
# The server gives this many at a time.
PAGE = 3_000
# The fields that are read, the layer, and its last number when it was reviewed.
LAYERS = {
    "paris": (f"{_BASE}/EMPRISE_BATIE_PARIS/MapServer/0", 128_210, ("an_const", "an_rehab", "c_perconst", "h_med", "b_dalle", "c_forme_toit", "c_toiture_mat")),
    "around": (f"{_BASE}/EMPRISE_BATIE_PETITE_COURONNE/MapServer/0", 995_114, ("an_const", "an_rehab", "c_perconst", "h_med", "b_dalle")),
}
# The years of each period (c_perconst). 99 is not dated.
PERIODS = {1: (None, 1800), 2: (1801, 1850), 3: (1851, 1914), 5: (1915, 1939), 6: (1940, 1967), 7: (1968, 1975), 8: (1976, 1981), 9: (1982, 1989),
           10: (1990, 1999), 11: (2000, 2007), 12: (2008, 2025)}


def _page(layer: str, first: int) -> Download:
    url, _, fields = LAYERS[layer]
    query = {"where": f"OBJECTID>={first} AND OBJECTID<{first + PAGE}", "outFields": ",".join(fields), "orderByFields": "OBJECTID",
             "outSR": 4326, "geometryPrecision": 6, "f": "geojson"}
    return Download(f"{layer}-{first:06}.geojson", f"{url}/query?{urlencode(query)}", None)


DOWNLOADS = [_page(layer, first) for layer, (_, last, _) in LAYERS.items() for first in range(1, last + 1, PAGE)]


@dataclass(frozen=True)
class Row:
    """One building, or one part of it with a height of its own. Its outline is in longitude and latitude."""

    id: str
    shape: shapely.Geometry
    # The year, or the period it was built in, or neither.
    year: int | None
    period: int
    height: float | None
    # A slab or the roof of a ground floor between taller parts.
    slab: bool
    # Z: not a tiled, green or stone roof, which in Paris is mostly zinc.
    roof: str


def read(lock: SourceLock, data_dir: Path, layer: str) -> Iterator[Row]:
    """Every building of a layer. A few records have no outline, and those are left out."""
    for file in lock.files:
        if not file.name.startswith(f"{layer}-"):
            continue
        found = json.loads(raw_path(data_dir, file.sha256).read_bytes())
        if "features" not in found:
            raise ValueError(f"{file.name}: the server sent {str(found)[:200]}")
        for i, feature in enumerate(found["features"]):
            geometry, tags = feature.get("geometry"), feature["properties"]
            if not geometry or not geometry.get("coordinates"):
                continue
            year = tags.get("an_const")
            yield Row(f"{file.name.removesuffix('.geojson')}-{i}", shapely.geometry.shape(geometry), int(year) if year and 1000 < year < 2030 else None,
                      tags.get("c_perconst") or 99, tags.get("h_med"), tags.get("b_dalle") == "O", tags.get("c_toiture_mat") or "")
