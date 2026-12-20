"""Every building of New York City with the year it was finished and the height of its roof (NYC Office of Technology and
Innovation, BUILDING on NYC Open Data). The city's own outlines, from aerial pictures, with years from the property tax
roll for buildings before 2002."""

from __future__ import annotations

import csv
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import shapely

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "nyc-building-footprints-2026"
_URL = "https://data.cityofnewyork.us/resource/5zhs-2jue.csv"
FIELDS = ("objectid", "bin", "construction_year", "height_roof", "ground_elevation", "feature_code", "name", "the_geom")
# Records are asked for by their number, this many at a time, up to the last number when the source was reviewed.
PAGE, LAST = 50_000, 1_092_667
FEET = 0.3048
# What each feature code is (the dataset's documentation). The atlas draws buildings, those with a floor over the street
# and those being built, and leaves out canopies, tanks, sheds, trailers, bridges between buildings and garages.
BUILDINGS = {2100, 1006, 5100}


def _page(first: int) -> Download:
    query = {"$select": ",".join(FIELDS), "$where": f"objectid>={first} AND objectid<{first + PAGE}", "$order": "objectid", "$limit": PAGE + 1}
    return Download(f"building-{first:07}.csv", f"{_URL}?{urlencode(query)}", None)


DOWNLOADS = [_page(first) for first in range(1, LAST + 1, PAGE)]


@dataclass(frozen=True)
class Row:
    """A building, its outline in longitude and latitude. Year and height are None where the city does not know them."""

    bin: str
    shape: shapely.Geometry
    year: int | None
    # Metres from the ground to the roof.
    height: float | None
    kind: int
    name: str


def read(lock: SourceLock, data_dir: Path) -> Iterator[Row]:
    csv.field_size_limit(sys.maxsize)
    for file in lock.files:
        with raw_path(data_dir, file.sha256).open(newline="") as stream:
            rows = csv.DictReader(stream)
            if rows.fieldnames is None or "the_geom" not in rows.fieldnames:
                raise ValueError(f"{file.name}: the server sent no outlines")
            for row in rows:
                if not row["the_geom"] or int(row["feature_code"] or 0) not in BUILDINGS:
                    continue
                year = int(float(row["construction_year"] or 0))
                height = float(row["height_roof"] or 0) * FEET
                yield Row(row["bin"], shapely.from_wkt(row["the_geom"]), year if 1600 < year < 2030 else None, height if height > 1 else None,
                          int(row["feature_code"]), row["name"] or "")
