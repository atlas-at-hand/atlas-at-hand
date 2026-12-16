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


def mosaic(path: Path, east: range, north: range) -> tuple[np.ndarray, Affine]:
    """The squares of one 100 km square TQ, by their numbers from the west and from the south, as one north-up grid."""
    heights = np.full((len(north) * CELLS, len(east) * CELLS), np.nan)
    with zipfile.ZipFile(path) as whole:
        names = {m[1]: n for n in whole.namelist() if (m := re.match(r"data/tq/tq(\d\d)_.*\.zip$", n))}
        for column, e in enumerate(east):
            for row, n in enumerate(reversed(north)):
                with zipfile.ZipFile(io.BytesIO(whole.read(names[f"{e}{n}"]))) as square:
                    (grid,) = (name for name in square.namelist() if name.endswith(".asc"))
                    lines = square.read(grid).decode().splitlines()
                head = dict(line.split() for line in lines[:5])
                corner = (500_000 + e * 10_000, 100_000 + n * 10_000)
                if (int(head["xllcorner"]), int(head["yllcorner"])) != corner or int(head["cellsize"]) != STEP:
                    raise ValueError(f"TQ{e}{n} lies at {head}, not at {corner}")
                heights[row * CELLS:(row + 1) * CELLS, column * CELLS:(column + 1) * CELLS] = [[float(v) for v in line.split()] for line in lines[5:5 + CELLS]]
    return heights, Affine(STEP, 0, 500_000 + east[0] * 10_000, 0, -STEP, 100_000 + (north[-1] + 1) * 10_000)
