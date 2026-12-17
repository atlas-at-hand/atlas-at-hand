"""The bare ground of Mexico City, every 5 metres (INEGI's terrain models of the 1:10,000 charts).

INEGI made them from points that cameras on satellites and aircraft measured, without buildings and trees. Each chart
is a zip with one text file of easting, northing and height, in UTM zone 14 north. Quirks are in the source-import skill.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import numpy as np
from affine import Affine

from atlas.fetch import Download

SOURCE_ID = "inegi-mdt-5m-mexico-city"
CRS = "EPSG:32614"
STEP = 5.0
_URL = ("https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/"
        "imagen_cartografica/1_10_000/lidar/Terreno_ASCII/{upc}_as.zip")
# The charts around the city, with the number of each in INEGI's catalogue: four rows of five, from the north-west.
CHARTS = (
    ("E14A29D4", "702825770525"),
    ("E14A29E3", "702825770648"),
    ("E14A29E4", "702825770686"),
    ("E14A29F3", "702825770808"),
    ("E14A29F4", "702825770846"),
    ("E14A39A2", "889463794370"),
    ("E14A39B1", "889463839682"),
    ("E14A39B2", "889463839699"),
    ("E14A39C1", "889463839729"),
    ("E14A39C2", "889463839736"),
    ("E14A39A4", "889463794417"),
    ("E14A39B3", "889463839705"),
    ("E14A39B4", "889463839712"),
    ("E14A39C3", "889463839743"),
    ("E14A39C4", "889463839750"),
    ("E14A39D2", "889463853473"),
    ("E14A39E1", "889463839767"),
    ("E14A39E2", "889463839774"),
    ("E14A39F1", "889463839804"),
    ("E14A39F2", "889463839811"),
)
DOWNLOADS = [Download(f"{key.lower()}_as.zip", _URL.format(upc=upc), None) for key, upc in CHARTS]


def read(path: Path) -> tuple[np.ndarray, Affine]:
    """The heights of one chart as a grid from the north-west, NaN where it has none, and where its corner lies."""
    with zipfile.ZipFile(path) as archive:
        name = next(n for n in archive.namelist() if n.lower().endswith(".xyz"))
        rows = np.loadtxt(io.TextIOWrapper(archive.open(name), "latin-1"), dtype=float)
    east, north, height = rows.T
    west, top = east.min(), north.max()
    column, row = np.rint((east - west) / STEP).astype(int), np.rint((top - north) / STEP).astype(int)
    grid = np.full((row.max() + 1, column.max() + 1), np.nan)
    grid[row, column] = height
    return grid, Affine(STEP, 0, west - STEP / 2, 0, -STEP, top + STEP / 2)
