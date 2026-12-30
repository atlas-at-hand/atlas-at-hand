"""England's bare ground and its surface with roofs and trees, every 2 metres (the Environment Agency's LIDAR Composite of 2022).

The agency's server makes a zip file for each square of 5 km when it is asked for one, with a GeoTIFF and its metadata.
The zip's times differ each time, so the lock holds the SHA-256 of the first download only.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine

from atlas.fetch import Download

SOURCE_ID = "ea-lidar-composite-2022"
CRS = "EPSG:27700"
STEP, SIDE = 2, 5_000
GROUND, SURFACE = "lidar_composite_dtm", "lidar_composite_last_return_dsm"
# The south-west corners of the squares of 100 km that the cities lie in: Oxford on the border of SP and SU.
CORNERS = {"SP": (400_000, 200_000), "SU": (400_000, 100_000)}
# The south-west corners of each city's squares of 5 km, in kilometres of the national grid: from the west and from the south.
OXFORD = (range(435, 465, 5), range(190, 220, 5))


def square(east: int, north: int) -> str:
    """The name the server gives the square of 5 km with this south-west corner, in kilometres: SP5005 for the north-west of SP50."""
    for name, (west, south) in CORNERS.items():
        e, n = east - west // 1000, north - south // 1000
        if 0 <= e < 100 and 0 <= n < 100:
            return f"{name}{e:02d}{n:02d}"
    raise ValueError(f"no square of 100 km for {east}, {north}")


def _name(product: str, tile: str) -> str:
    return f"{product}-{tile}.zip"


DOWNLOADS = [Download(_name(product, tile), f"https://environment.data.gov.uk/tiles/collections/survey/{product}/2022/{STEP}/{tile}", None)
             for product in (GROUND, SURFACE) for tile in (square(e, n) for e in OXFORD[0] for n in OXFORD[1])]


def mosaic(path_of, product: str, squares: tuple[range, range]) -> tuple[np.ndarray, Affine]:
    """A city's squares as one north-up grid, with NaN where the survey has no height. `path_of` finds a stored file by its name."""
    east, north = squares
    cells = SIDE // STEP
    out = np.full((len(north) * cells, len(east) * cells), np.nan, np.float32)
    top = (north[-1] + 5) * 1000
    for i, e in enumerate(east):
        for j, n in enumerate(reversed(north)):
            out[j * cells:(j + 1) * cells, i * cells:(i + 1) * cells] = _read(path_of(_name(product, square(e, n))), e * 1000, (n + 5) * 1000)
    return out, Affine(STEP, 0, east[0] * 1000, 0, -STEP, top)


def _read(path: Path, west: int, top: int) -> np.ndarray:
    """One square. A survey's edge may leave its picture smaller than the square, so it is put where its corner says."""
    cells = SIDE // STEP
    out = np.full((cells, cells), np.nan, np.float32)
    with zipfile.ZipFile(path) as whole:
        (name,) = (n for n in whole.namelist() if n.endswith(".tif"))
        data = whole.read(name)
    with rasterio.MemoryFile(data) as file, file.open() as source:
        if source.res != (STEP, STEP) or source.crs.to_epsg() != 27700:
            raise ValueError(f"{name} has cells of {source.res} in {source.crs}")
        heights = np.ma.filled(source.read(1, masked=True).astype(np.float32), np.nan)
        column, row = round((source.transform.c - west) / STEP), round((top - source.transform.f) / STEP)
    heights = heights[max(-row, 0):, max(-column, 0):]
    row, column = max(row, 0), max(column, 0)
    part = heights[:cells - row, :cells - column]
    out[row:row + part.shape[0], column:column + part.shape[1]] = np.where(part < -50, np.nan, part)
    return out
