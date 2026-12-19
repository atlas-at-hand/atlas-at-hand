"""The National Inventory of Architectural Heritage: points of buildings and structures surveyed from 1990 on, each with
the span of years in which it was built (from about 1700, the NIAH's scope).

It comes from the department's map service as GeoJSON in longitude and latitude, in pages for the square around Dublin.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "niah-buildings-2023"
_SERVICE = "https://services-eu1.arcgis.com/HyjXgkV6KGMSF3jt/arcgis/rest/services/NIAHBuildingsOpenData/FeatureServer/0/query"
# West, south, east and north around Dublin's square, and the records in it when they were reviewed: 6,990.
BOX = "-6.47,53.22,-6.04,53.47"
FIELDS = ("REG_NO", "NAME", "ORIGINAL_TYPE", "DATEFROM", "DATETO", "RATING", "NUMBER", "STREET1")
PAGE, RECORDS = 2000, 6990


def _page(first: int) -> Download:
    query = {"where": "1=1", "geometry": BOX, "geometryType": "esriGeometryEnvelope", "inSR": 4326, "spatialRel": "esriSpatialRelIntersects",
             "outFields": ",".join(FIELDS), "outSR": 4326, "orderByFields": "OBJECTID_1", "resultOffset": first, "resultRecordCount": PAGE, "f": "geojson"}
    return Download(f"niah-{first:05}.json", f"{_SERVICE}?{urlencode(query)}", None)


DOWNLOADS = [_page(first) for first in range(0, RECORDS + PAGE, PAGE)]


@dataclass(frozen=True)
class Record:
    number: int
    lon: float
    lat: float
    name: str
    # What it was built as, such as "house" or "church/chapel".
    use: str
    # The first and last year it may have been built in.
    first: int
    last: int


def read(lock: SourceLock, data_dir: Path) -> Iterator[Record]:
    """Every record with a place and years, each once."""
    seen = set()
    for file in lock.files:
        found = json.loads(raw_path(data_dir, file.sha256).read_bytes())
        if "features" not in found:
            raise ValueError(f"{file.name}: the server sent {str(found)[:200]}")
        for feature in found["features"]:
            tags, shape = feature["properties"], feature.get("geometry")
            if not shape or not tags.get("DATEFROM") or not tags.get("DATETO") or tags["REG_NO"] in seen:
                continue
            seen.add(tags["REG_NO"])
            lon, lat = shape["coordinates"][:2]
            yield Record(tags["REG_NO"], lon, lat, tags.get("NAME") or "", tags.get("ORIGINAL_TYPE") or "", int(tags["DATEFROM"]), int(tags["DATETO"]))
