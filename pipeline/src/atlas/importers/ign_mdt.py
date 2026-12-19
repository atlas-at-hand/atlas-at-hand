"""The bare ground around Madrid every 5 metres (MDT05, the terrain model of Spain's Instituto Geográfico Nacional).

IGN serves it through its INSPIRE coverage service. The atlas asks for 16 squares of 7 kilometres as text grids, which
keep the centimetres; the service's GeoTIFFs round them to whole metres. Each answer is a MIME message with the grid
in its first part, stored as delivered.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from affine import Affine

from atlas.fetch import Download

SOURCE_ID = "ign-mdt05-madrid"
CRS = "EPSG:25830"
STEP = 5.0
# West and south of the squares' corner, in ETRS89 / UTM zone 30 north, and the side of a square.
WEST, SOUTH, SIDE, COUNT = 426_000, 4_460_500, 7_000, 4
_URL = ("https://servicios.idee.es/wcs-inspire/mdt?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&CoverageId=Elevacion25830_5"
        "&SUBSET=x({w},{e})&SUBSET=y({s},{n})&FORMAT=application/asc")


def squares(west: int, south: int) -> list[Download]:
    """The squares of a city's ground, from the corner at `west` and `south`."""
    return [
        Download(f"mdt05-{column}-{row}.asc", _URL.format(w=west + column * SIDE, e=west + (column + 1) * SIDE, s=south + row * SIDE, n=south + (row + 1) * SIDE), None)
        for row in range(COUNT) for column in range(COUNT)
    ]


DOWNLOADS = squares(WEST, SOUTH)


def read(path: Path) -> tuple[np.ndarray, Affine]:
    """The heights of one square as a grid from the north-west, NaN where it has none, and where its corner lies."""
    text = path.read_bytes().decode("ascii", "replace")
    start = text.index("ncols")
    body = text[start:text.index("--wcs", start)]
    lines = body.split("\n")
    # The header's lines begin with a word: five of them, and a sixth if the grid has gaps.
    skip = next(i for i, line in enumerate(lines) if line.split() and not line.split()[0][0].isalpha())
    header = {k.lower(): float(v) for k, v in (line.split() for line in lines[:skip])}
    grid = np.loadtxt(io.StringIO("\n".join(lines[skip:])), dtype=float, ndmin=2)
    rows, columns = int(header["nrows"]), int(header["ncols"])
    if grid.shape != (rows, columns):
        raise ValueError(f"{path.name}: {grid.shape} heights, expected {rows} by {columns}")
    if "nodata_value" in header:
        grid[grid == header["nodata_value"]] = np.nan
    grid[(grid < -100) | (grid > 5000)] = np.nan
    cell = header["cellsize"]
    return grid, Affine(cell, 0, header["xllcorner"], 0, -cell, header["yllcorner"] + rows * cell)
