"""The bare ground of Great Britain every 50 metres (OS Terrain 50), in a zip file with a zip file per square of 10 km."""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import numpy as np
from affine import Affine

from atlas.fetch import Download

SOURCE_ID = "os-terrain-50-2026"
CRS = "EPSG:27700"
STEP = 50
# Cells along a side of a square.
CELLS = 200
FILE = "terr50_gagg_gb.zip"
DOWNLOADS = [Download(FILE, "https://api.os.uk/downloads/v1/products/Terrain50/downloads?area=GB&format=ASCII+Grid+and+GML+%28Grid%29&redirect", "feba9008db55cdcb5c5e5b7896e3428b")]
# The south-west corners of the squares of 100 km that the cities lie in: London in TQ, Edinburgh in NT and York in SE.
CORNERS = {"tq": (500_000, 100_000), "nt": (300_000, 600_000), "se": (400_000, 400_000)}


def mosaic(path: Path, east: range, north: range, square: str = "tq") -> tuple[np.ndarray, Affine]:
    """The squares of one 100 km square, by their numbers from the west and from the south, as one north-up grid."""
    west, south = CORNERS[square]
    heights = np.full((len(north) * CELLS, len(east) * CELLS), np.nan)
    with zipfile.ZipFile(path) as whole:
        names = {m[1]: n for n in whole.namelist() if (m := re.match(rf"data/{square}/{square}(\d\d)_.*\.zip$", n))}
        for column, e in enumerate(east):
            for row, n in enumerate(reversed(north)):
                with zipfile.ZipFile(io.BytesIO(whole.read(names[f"{e}{n}"]))) as part:
                    (grid,) = (name for name in part.namelist() if name.endswith(".asc"))
                    lines = part.read(grid).decode().splitlines()
                head = dict(line.split() for line in lines[:5])
                corner = (west + e * 10_000, south + n * 10_000)
                if (int(head["xllcorner"]), int(head["yllcorner"])) != corner or int(head["cellsize"]) != STEP:
                    raise ValueError(f"{square.upper()}{e}{n} lies at {head}, not at {corner}")
                heights[row * CELLS:(row + 1) * CELLS, column * CELLS:(column + 1) * CELLS] = [[float(v) for v in line.split()] for line in lines[5:5 + CELLS]]
    return heights, Affine(STEP, 0, west + east[0] * 10_000, 0, -STEP, south + (north[-1] + 1) * 10_000)
