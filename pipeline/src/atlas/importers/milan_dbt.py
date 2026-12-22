"""The heights of the buildings of the commune of Milan in 2020 (Database Topografico 2020 of the Comune di Milano).

The city serves one zip of 597 MB with 1,754 files. The atlas needs one layer, the volumes that make up the buildings
(UN_VOL), and asks for the bytes of its two files alone, as atlas.importers.paleomist does. Quirks are in the source-import
skill.
"""

from __future__ import annotations

import struct
from collections.abc import Iterator
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
import shapely

from atlas.fetch import Download
from atlas.importers.dams import table
from atlas.importers.paleomist import Entry, extract, http_range

SOURCE_ID = "milan-dbt-2020"
ZIP_URL = "https://gisportal.comune.milano.it/download/area_download/SIT/DBT2020/DBT_2020.zip"
SHAPES = Entry("DBT 2020 - SHAPE/UN_VOL.shp", 315558297, 23133139, 96098480, 0xAF68EBAE)
TABLE = Entry("DBT 2020 - SHAPE/UN_VOL.dbf", 311469924, 4087978, 99614574, 0x471735ED)
SHAPES_FILE, TABLE_FILE = "UN_VOL.shp", "UN_VOL.dbf"
DOWNLOADS = [Download(file, f"{ZIP_URL}#{entry.name}", None, write=partial(extract, entry, read=partial(http_range, ZIP_URL)))
             for file, entry in ((SHAPES_FILE, SHAPES), (TABLE_FILE, TABLE))]
CRS = "EPSG:7791"
# Volumes that stand on the ground. The others hang over it, such as passages, roofs over yards and bridges between houses.
ON_THE_GROUND = "01"
POLYGON_Z = 15


@dataclass(frozen=True)
class Volume:
    # UTM zone 32, x and y.
    shape: shapely.Polygon
    # Metres from the ground beside it to its eaves.
    height: float


def read(shapes: Path, rows: Path) -> list[Volume]:
    """The volumes that stand on the ground, with their heights."""
    return [Volume(shapely.Polygon(rings[0], rings[1:]), float(row["UN_VOL_AV"])) for rings, row in zip(_rings(shapes.read_bytes()), table(rows.read_bytes()), strict=True)
            if row["UN_VOL_POR"] == ON_THE_GROUND]


def _rings(raw: bytes) -> Iterator[list[np.ndarray]]:
    """The rings of every record of a shapefile of polygons with heights, without the heights."""
    at = 100
    while at < len(raw):
        words, = struct.unpack(">i", raw[at + 4:at + 8])
        kind, = struct.unpack("<i", raw[at + 8:at + 12])
        if kind != POLYGON_Z:
            raise ValueError(f"a record of shape type {kind} among polygons with heights")
        parts, points = struct.unpack("<2i", raw[at + 44:at + 52])
        starts = [*struct.unpack(f"<{parts}i", raw[at + 52:at + 52 + 4 * parts]), points]
        xy = np.frombuffer(raw, "<f8", points * 2, at + 52 + 4 * parts).reshape(-1, 2)
        yield [xy[a:b] for a, b in zip(starts, starts[1:], strict=False)]
        at += 8 + words * 2
