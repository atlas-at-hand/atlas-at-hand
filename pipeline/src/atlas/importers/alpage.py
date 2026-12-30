"""Paris from the Roman town to 1860, as the historians of the ALPAGE project mapped it."""

from __future__ import annotations

import sqlite3
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.fetch import Download

SOURCE_ID = "alpage-2026"
FILE = "Donnees_SIG_ALPAGE.zip"
DOWNLOADS = [Download(FILE, f"https://alpage.huma-num.fr/wp-content/uploads/2026/09/{FILE}", None)]
CRS = "EPSG:2154"
# How many bytes a shape in a GeoPackage has between its header and its WKB, by the kind of its envelope.
_ENVELOPE = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}


@dataclass(frozen=True)
class Feature:
    tags: dict[str, str | int | float | None]
    # Lambert 93, in metres.
    shape: BaseGeometry


def _geometry(blob: bytes) -> BaseGeometry | None:
    """The shape, or None for one that is broken, such as a ring of two points."""
    if blob[:2] != b"GP":
        raise ValueError("not a shape of a GeoPackage")
    return shapely.force_2d(shapely.from_wkb(blob[8 + _ENVELOPE[blob[3] >> 1 & 7]:], on_invalid="ignore"))


class Archive:
    """The layers of the project's archive, each a GeoPackage of its own."""

    def __init__(self, path: Path):
        self.zip = zipfile.ZipFile(path)
        self.names = {PurePosixPath(n).stem: n for n in self.zip.namelist() if n.endswith(".gpkg")}

    def read(self, layer: str) -> list[Feature]:
        """Every feature of a layer that has a shape."""
        base = sqlite3.connect(":memory:")
        base.deserialize(self.zip.read(self.names[layer]))
        try:
            table, column = base.execute("SELECT table_name, column_name FROM gpkg_geometry_columns").fetchone()
            rows = base.execute('SELECT * FROM "{}"'.format(table.replace('"', '""')))
            fields = [c[0] for c in rows.description]
            at = fields.index(column)
            return [Feature({f: v for f, v in zip(fields, row, strict=True) if f != column}, shape)
                    for row in rows if row[at] for shape in (_geometry(row[at]),) if shape is not None]
        finally:
            base.close()
