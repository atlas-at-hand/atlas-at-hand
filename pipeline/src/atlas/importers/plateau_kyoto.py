"""Buildings of the city of Kyoto from PLATEAU, as outlines with their heights (Pacific Spatial Solutions' "Flateau").

PLATEAU, the 3D city models of Japan's Ministry of Land, Infrastructure, Transport and Tourism, holds every building of
the city of Kyoto with its height measured from the air. Flateau keeps their outlines and attributes as one Parquet file
per city. Quirks are in the source-import skill.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pyarrow.parquet as pq
import shapely

from atlas.fetch import Download

SOURCE_ID = "plateau-kyoto-2023"
FILE = "26100_kyoto-shi_2023_building_lod0.parquet"
DOWNLOADS = [Download(FILE, f"https://data.source.coop/pacificspatial/flateau/parquet/{FILE}", None)]
COLUMNS = ("building_id", "class", "measured_height", "GEOM", "cal_xmin", "cal_xmax", "cal_ymin", "cal_ymax")
# The class of structure, written as a code in some wards and as words in others.
SOLID = {"3002", "3004", "堅ろう建物", "堅ろう無壁舎"}
OPEN = {"3003", "3004", "普通無壁舎", "堅ろう無壁舎"}


@dataclass(frozen=True)
class House:
    id: str
    # In longitude and latitude.
    shape: shapely.Geometry
    # Of concrete or steel, rather than mostly of wood.
    solid: bool
    # A roof without walls, such as a carport or a shed for bicycles.
    open: bool
    # From the ground to the highest point, in metres, or None.
    height: float | None


def read(path: Path, box: tuple[float, float, float, float]) -> Iterator[House]:
    """The buildings whose middle lies in a box of west, south, east and north."""
    west, south, east, north = box
    table = pq.read_table(path, columns=list(COLUMNS))
    x = (table.column("cal_xmin").to_numpy() + table.column("cal_xmax").to_numpy()) / 2
    y = (table.column("cal_ymin").to_numpy() + table.column("cal_ymax").to_numpy()) / 2
    rows = table.filter((x > west) & (x < east) & (y > south) & (y < north)).to_pylist()
    # The outlines are longitude first, whatever the file's CRS says of its axes.
    shapes = shapely.from_wkb([row["GEOM"] for row in rows])
    for row, shape in zip(rows, shapes, strict=True):
        kind = row["class"] or ""
        yield House(row["building_id"], shape, kind in SOLID, kind in OPEN, row["measured_height"])
