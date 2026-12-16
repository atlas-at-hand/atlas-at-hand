"""The year and the height of buildings of London, from volunteers and from the Alan Turing Institute's reading of old maps
(Colouring London). It has points and no outlines, as those belong to the Ordnance Survey."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "colouring-london-2026"
FILE = "building_attributes.csv"
# The archive of 7.9 GB is mostly a log of edits, and nothing in it is compressed, so the one table that is read can be
# taken out of its middle by its bytes.
DOWNLOADS = [Download(FILE, "https://cl-production.uksouth.cloudapp.azure.com/downloads/data-extract-2026-01-05-05_00_01.zip#bytes=7358-2232175903", None)]


@dataclass(frozen=True)
class Row:
    lat: float
    lon: float
    # A way or a relation of OpenStreetMap, where the project knows it.
    osm: str
    # The year, and the first and last it can be. A year from old maps is that of the first map that shows the building.
    year: int | None
    low: int | None
    high: int | None
    # Metres to the top of the roof.
    height: float | None
    storeys: int | None
    # I, II* or II for a protected building.
    grade: str


def _number(text: str) -> float | None:
    try:
        return float(text) or None
    except ValueError:
        return None


def read(path: Path, box: tuple[float, float, float, float]) -> Iterator[Row]:
    """Every building with a place inside a box of west, south, east and north about which something is known."""
    west, south, east, north = box
    with path.open(encoding="utf-8", errors="replace", newline="") as file:
        rows = csv.reader(file)
        at = {name: i for i, name in enumerate(next(rows))}
        fields = [at[f] for f in ("location_latitude", "location_longitude", "ref_osm_id", "date_year", "date_lower", "date_upper",
                                  "size_height_apex", "size_storeys_core", "planning_list_grade")]
        for row in rows:
            if len(row) < len(at):
                continue
            lat, lon, osm, year, low, high, height, storeys, grade = (row[i] for i in fields)
            if not lat or not lon or not (south < float(lat) < north and west < float(lon) < east):
                continue
            years = [int(n) if n and 900 < n < 2030 else None for n in map(_number, (year, low, high))]
            grade = grade if grade in ("I", "II*", "II") else ""
            if any(years) or _number(height) or grade:
                floors = _number(storeys)
                yield Row(float(lat), float(lon), osm, *years, _number(height), int(floors) if floors else None, grade)
