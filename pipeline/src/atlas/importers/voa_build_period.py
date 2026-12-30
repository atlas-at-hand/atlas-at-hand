"""When the homes of each small area of England were built, by period (Valuation Office Agency), and where the areas lie (ONS)."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path
from urllib.parse import urlencode

import numpy as np
import shapely

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "voa-build-period-2026"
TABLE = "CTSOP_4_1.zip"
_IN_TABLE = "CTSOP_4_1/CTSOP4_1_2026_03_31.csv"
_AREAS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/LSOA_2021_EW_BFE_V10_RUC/FeatureServer/3/query"
# The server gives this many areas at a time. 3,552 touch London's plane.
PAGE, PAGES = 1000, 4
# West, south, east and north of the areas that are asked for, around London and around York, whose 200 or so fit on one page.
BOX = (-0.30, 51.385, 0.09, 51.632)
YORK, YORK_BOX = "areas-york.geojson", (-1.285, 53.840, -0.880, 54.078)


def _page(number: int, name: str = "", box: tuple[float, ...] = BOX) -> Download:
    query = {"where": "1=1", "geometry": ",".join(map(str, box)), "geometryType": "esriGeometryEnvelope", "inSR": 4326, "spatialRel": "esriSpatialRelIntersects",
             "outFields": "LSOA21CD", "orderByFields": "LSOA21CD", "resultOffset": number * PAGE, "resultRecordCount": PAGE, "outSR": 4326,
             "geometryPrecision": 6, "maxAllowableOffset": 0.00005, "f": "geojson"}
    return Download(name or f"areas-{number}.geojson", f"{_AREAS}?{urlencode(query)}", None)


DOWNLOADS = [Download(TABLE, "https://assets.publishing.service.gov.uk/media/6aa93b422f29b388848184b8/CTSOP_4_1.zip", None), *(_page(i) for i in range(PAGES)), _page(0, YORK, YORK_BOX)]

# The periods with the first and the last year of each. Nothing was counted as built from 1940 to 1944.
PERIODS = ((None, 1899), (1900, 1918), (1919, 1929), (1930, 1939), (1945, 1954), (1955, 1964), (1965, 1972), (1973, 1982), (1983, 1992), (1993, 1999),
           (2000, 2008), *((y, y) for y in range(2009, 2027)))


def _column(period: tuple[int | None, int]) -> str:
    first, last = period
    return "bp_pre_1900" if first is None else f"bp_{first}" if first == last else f"bp_{first}_{last}"


def homes(lock: SourceLock, data_dir: Path) -> dict[str, np.ndarray]:
    """The number of homes of each period per area, rounded to tens by the agency. "[c]" hides a number from 1 to 4."""
    with zipfile.ZipFile(raw_path(data_dir, lock.get(TABLE).sha256)) as archive, archive.open(_IN_TABLE) as file:
        rows = csv.DictReader(io.TextIOWrapper(file, "utf-8-sig"))
        return {row["ecode"]: np.array([2 if row[_column(p)] == "[c]" else int(row[_column(p)] or 0) for p in PERIODS], float)
                for row in rows if row["geography"] == "LSOA" and row["band"] == "All"}


def areas(lock: SourceLock, data_dir: Path, names: tuple[str, ...] = tuple(f"areas-{i}.geojson" for i in range(PAGES))) -> list[tuple[str, shapely.Geometry]]:
    """The code and the outline of each area, in longitude and latitude: London's, or those of the files named."""
    found: dict[str, shapely.Geometry] = {}
    for name in names:
        page = json.loads(raw_path(data_dir, lock.get(name).sha256).read_bytes())
        if "features" not in page:
            raise ValueError(f"{name}: the server sent {str(page)[:200]}")
        for feature in page["features"]:
            if feature["geometry"]:
                found[feature["properties"]["LSOA21CD"]] = shapely.geometry.shape(feature["geometry"])
    return sorted(found.items())
