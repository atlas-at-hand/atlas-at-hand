"""The buildings around Miami with their heights and the years they were built (Miami-Dade County, Building Footprint Ubid
Folio): the county's outlines from aerial pictures and laser scans, joined to the property appraiser's roll by the number
of the parcel (folio).

The layer's map service gives the outlines as GeoJSON in longitude and latitude, 2,000 to a page. A parcel of
condominiums has no year there ("REFERENCE FOLIO"), so the first year of its flats comes from the roll itself (Property
Point View), counted by the service for each parcel. The roll also names owners and their addresses, which are never
asked for.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import shapely

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "miami-dade-buildings-2026"
_SERVICES = "https://services.arcgis.com/8Pc9XBTAsYuxx9Ny/arcgis/rest/services"
_OUTLINES = f"{_SERVICES}/BuildingFootprintUBIDFolio_gdb/FeatureServer/0/query"
_ROLL = f"{_SERVICES}/PaGISView_gdb/FeatureServer/0/query"
# West, south, east and north of the box that is asked for, in degrees, a little larger than the city's square.
BOX = (-80.333, 25.652, -80.060, 25.898)
FIELDS = ("OBJECTID", "FOLIO", "PARENT_FOLIO", "TYPE", "BLDG_HEIGHT", "FLOORS", "UNITS", "YEAR_BUILT", "BLDG_TYPE")
PAGE = 2000
# How many outlines the box had when the source was reviewed, and how many parcels of condominiums the county had.
OUTLINES, CONDOMINIUMS = 234_000, 8_000
FEET = 0.3048
# Degrees that a corner may lie off the line between its neighbours before it is kept, about 30 centimetres: the county's
# outlines have three corners at each corner of a house.
OFFSET = 0.000003


def _outlines(first: int) -> Download:
    query = {"where": "1=1", "geometry": ",".join(map(str, BOX)), "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outFields": ",".join(FIELDS),
             "orderByFields": "OBJECTID", "resultOffset": first, "resultRecordCount": PAGE, "outSR": 4326, "geometryPrecision": 6,
             "maxAllowableOffset": OFFSET, "f": "geojson"}
    return Download(f"outlines-{first:06}.geojson", f"{_OUTLINES}?{urlencode(query)}", None)


def _condominiums(first: int) -> Download:
    counted = [{"statisticType": how, "onStatisticField": field, "outStatisticFieldName": name}
               for how, field, name in (("min", "YEAR_BUILT", "year"), ("max", "FLOOR_COUNT", "floors"), ("count", "OBJECTID", "units"))]
    query = {"where": "YEAR_BUILT>0 AND CONDO_FLAG='Y'", "groupByFieldsForStatistics": "PARENT_FOLIO", "outStatistics": json.dumps(counted),
             "orderByFields": "PARENT_FOLIO", "resultOffset": first, "resultRecordCount": PAGE, "f": "json"}
    return Download(f"condominiums-{first:06}.json", f"{_ROLL}?{urlencode(query)}", None)


DOWNLOADS = [*(_outlines(first) for first in range(0, OUTLINES, PAGE)), *(_condominiums(first) for first in range(0, CONDOMINIUMS, PAGE))]


@dataclass(frozen=True)
class Row:
    """A building, its outline in longitude and latitude."""

    id: str
    shape: shapely.Geometry
    # The year on the property roll, or 0 where it gives none.
    year: int
    # Metres from the ground to the roof, or 0.
    height: float
    floors: int
    # What the roll says the parcel is used for, such as "RESIDENTIAL - SINGLE FAMILY : 1 UNIT", or "".
    use: str
    # Whether the county counts it among the large buildings.
    large: bool


def _page(path: Path, name: str) -> list[dict]:
    page = json.loads(path.read_bytes())
    if "features" not in page:
        raise ValueError(f"{name}: the server sent no buildings but {str(page)[:200]}")
    return page["features"]


def read(lock: SourceLock, data_dir: Path) -> Iterator[Row]:
    """Every building with an outline, once, from all pages."""
    years: dict[str, tuple[int, int]] = {}
    for file in lock.files:
        if file.name.startswith("condominiums"):
            for feature in _page(raw_path(data_dir, file.sha256), file.name):
                p = feature["attributes"]
                years[p["PARENT_FOLIO"]] = int(p["year"]), int(p["floors"] or 0)
    seen: set[int] = set()
    for file in lock.files:
        if not file.name.startswith("outlines"):
            continue
        for feature in _page(raw_path(data_dir, file.sha256), file.name):
            p = feature["properties"]
            if not feature.get("geometry") or p["OBJECTID"] in seen:
                continue
            seen.add(p["OBJECTID"])
            year, floors = int(p["YEAR_BUILT"] or 0), int(p["FLOORS"] or 0)
            if not year:
                year, more = next((years[f] for f in (p["PARENT_FOLIO"], p["FOLIO"]) if f in years), (0, 0))
                floors = floors or more
            yield Row(f"m{p['OBJECTID']}", shapely.geometry.shape(feature["geometry"]), year if 1800 < year < 2030 else 0,
                      float(p["BLDG_HEIGHT"] or 0) * FEET, floors, (p["BLDG_TYPE"] or "").strip(), p["TYPE"] == "L")
