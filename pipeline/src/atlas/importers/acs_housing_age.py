"""When the homes of each small area around Philadelphia were built, by decade (U.S. Census Bureau, American Community
Survey, table B25034 of the five years to 2024), and where the areas, called block groups, lie."""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import numpy as np
import shapely

from atlas import shapefile
from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "acs-housing-age-2024"
TABLE = "acsdt5y2024-b25034.dat"
# The two states that share the Delaware: Pennsylvania and New Jersey, by their census numbers.
STATES = ("42", "34")
AREAS = tuple(f"cb_2024_{state}_bg_500k.zip" for state in STATES)
_CENSUS = "https://www2.census.gov"
DOWNLOADS = [Download(TABLE, f"{_CENSUS}/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/{TABLE}", None),
             *(Download(name, f"{_CENSUS}/geo/tiger/GENZ2024/shp/{name}", None) for name in AREAS)]
# The table's columns from the oldest homes on, with the first and the last year of each. The oldest period has no first year.
PERIODS = ((None, 1939), (1940, 1949), (1950, 1959), (1960, 1969), (1970, 1979), (1980, 1989), (1990, 1999), (2000, 2009), (2010, 2019), (2020, 2024))
COLUMNS = tuple(f"B25034_E{number:03d}" for number in range(11, 1, -1))
# A block group in the summary file: level 150, no component, United States.
_LEVEL = "1500000US"


def homes(lock: SourceLock, data_dir: Path) -> dict[str, np.ndarray]:
    """The estimated number of homes of each period per block group, by its census number."""
    starts = tuple(_LEVEL + state for state in STATES)
    with raw_path(data_dir, lock.get(TABLE).sha256).open(encoding="utf-8", newline="") as file:
        rows = csv.DictReader(file, delimiter="|")
        return {row["GEO_ID"].removeprefix(_LEVEL): np.array([float(row[c] or 0) for c in COLUMNS]) for row in rows if row["GEO_ID"].startswith(starts)}


def areas(lock: SourceLock, data_dir: Path) -> list[tuple[str, shapely.Geometry]]:
    """The number and the outline of each block group, in longitude and latitude (NAD83)."""
    out = []
    for name in AREAS:
        with zipfile.ZipFile(raw_path(data_dir, lock.get(name).sha256)) as archive:
            stem = name.removesuffix(".zip")
            shapes, table = shapefile.polygons(archive.read(f"{stem}.shp")), archive.read(f"{stem}.dbf")
        numbers = _column(table, "GEOID")
        if len(numbers) != len(shapes):
            raise ValueError(f"{name}: {len(shapes)} outlines and {len(numbers)} rows")
        # Filled even-odd, as rings of islands and holes come in any order.
        out += [(number, shapely.make_valid(shapely.build_area(shapely.multilinestrings([shapely.linestrings(r) for r in rings]))))
                for number, rings in zip(numbers, shapes, strict=True)]
    return out


def _column(table: bytes, name: str) -> list[str]:
    """One column of a dBASE table."""
    file = io.BytesIO(table)
    head = file.read(32)
    count, start, size = int.from_bytes(head[4:8], "little"), int.from_bytes(head[8:10], "little"), int.from_bytes(head[10:12], "little")
    at = 1
    while (field := file.read(32))[0] != 0x0D:
        if field[:11].split(b"\0")[0].decode() == name:
            return [table[start + i * size + at:start + i * size + at + field[16]].decode().strip() for i in range(count)]
        at += field[16]
    raise ValueError(f"the table has no column {name}")
