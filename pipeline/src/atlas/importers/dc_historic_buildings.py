"""Historical data on the buildings of Washington, D.C., from the DC Historic Preservation Office (Open Data DC): an
outline per building with the year it was built, mostly from the building permits of 1877 to 1949, and what it was
built of, how high and what for. The layer's map service gives it as GeoJSON in longitude and latitude, 2,000 buildings
to a page. (Open Data DC's own download link answers "being generated" for minutes at a time.)"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import shapely

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "dc-historic-buildings-2017"
_LAYER = "https://services.arcgis.com/neT9SoYxizqTHZPH/arcgis/rest/services/DC_HistoricalBuildings2017/FeatureServer/0/query"
FIELDS = ("MAPYEAR", "STORIES", "HOUSE_TYPE", "MATERIAL", "PURPOSE", "RAZEDFLAG", "EXTANT", "PERMITSSOURCE", "OBJECTID")
PAGE = 2000
# How many buildings there were when the source was reviewed.
COUNT = 126_809


def _page(first: int) -> Download:
    query = {"where": "1=1", "outFields": ",".join(FIELDS), "orderByFields": "OBJECTID", "resultOffset": first, "resultRecordCount": PAGE,
             "outSR": 4326, "f": "geojson"}
    return Download(f"dc-historical-buildings-{first:06}.geojson", f"{_LAYER}?{urlencode(query)}", None)


DOWNLOADS = [_page(first) for first in range(0, COUNT + PAGE, PAGE)]


@dataclass(frozen=True)
class Row:
    shape: shapely.Geometry
    # The year the building was built (MAPYEAR), or 0 where none is given.
    year: int
    stories: float
    # rowhouse, detached, semi-det, duplex and others, or "".
    house: str
    material: str
    purpose: str
    razed: bool
    # Where the year comes from: a permit, a map, a directory, the tax office.
    source: str


def read(lock: SourceLock, data_dir: Path) -> Iterator[Row]:
    """Every building with an outline, from all pages. The service names its fields in mixed case."""
    for file in lock.files:
        for feature in json.loads(raw_path(data_dir, file.sha256).read_bytes())["features"]:
            if not feature.get("geometry"):
                continue
            p = {k.upper(): v for k, v in feature["properties"].items()}
            year = p.get("MAPYEAR") or 0
            yield Row(shapely.geometry.shape(feature["geometry"]), int(year) if 1700 < year < 2030 else 0, float(p.get("STORIES") or 0),
                      (p.get("HOUSE_TYPE") or "").strip().lower(), (p.get("MATERIAL") or "").strip().lower(), (p.get("PURPOSE") or "").strip().lower(),
                      p.get("RAZEDFLAG") == 1 or p.get("EXTANT") == 0, (p.get("PERMITSSOURCE") or "").strip())
