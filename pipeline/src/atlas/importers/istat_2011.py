"""When the homes of Lazio were built, per census section (Istat, census of 2011)."""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.fetch import Download
from atlas.importers.dams import shapes, table

SOURCE_ID = "istat-census-2011-lazio"
COUNTS, BOUNDS = "dati-cpa_2011.zip", "R12_11_WGS84.zip"
_BASE = "https://www.istat.it/storage/cartografia"
DOWNLOADS = [
    Download(COUNTS, f"{_BASE}/variabili-censuarie/{COUNTS}", None),
    Download(BOUNDS, f"{_BASE}/basi_territoriali/WGS_84_UTM/2011/{BOUNDS}", None),
]
CRS = "EPSG:32632"
# Columns E8 to E16, with the years they count. The first has no start in the source, and the last ends with the census.
PERIODS = {"E8": (None, 1918), "E9": (1919, 1945), "E10": (1946, 1960), "E11": (1961, 1970), "E12": (1971, 1980),
           "E13": (1981, 1990), "E14": (1991, 2000), "E15": (2001, 2005), "E16": (2006, 2011)}


@dataclass(frozen=True)
class Section:
    id: int
    # UTM zone 32.
    shape: BaseGeometry
    # Residential buildings per period, in the order of PERIODS.
    built: tuple[int, ...]


def read(counts: Path, bounds: Path, commune: int | None, region: int = 12) -> list[Section]:
    """The sections of a commune by its Istat number, or of the whole region, Lazio (12) unless another is named."""
    with zipfile.ZipFile(counts) as archive:
        text = archive.read(f"Sezioni di Censimento/R{region:02d}_indicatori_2011_sezioni.csv").decode("latin-1")
    built = {int(row["SEZ2011"]): tuple(int(row[c] or 0) for c in PERIODS)
             for row in csv.DictReader(io.StringIO(text), delimiter=";") if commune is None or int(row["PROCOM"]) == commune}
    layer = f"R{region:02d}_11_WGS84/R{region:02d}_11_WGS84"
    with zipfile.ZipFile(bounds) as archive:
        rows, rings = table(archive.read(f"{layer}.dbf")), shapes(archive.read(f"{layer}.shp"))
    out = []
    for row, parts in zip(rows, rings, strict=True):
        number = int(float(row["SEZ2011"]))
        if number not in built:
            continue
        # Rings of a shapefile: holes lie inside, so filling them even-odd gives the area.
        shape = shapely.Polygon()
        for part in parts:
            shape = shape.symmetric_difference(shapely.make_valid(shapely.Polygon(part)))
        out.append(Section(number, shape, built[number]))
    return out
