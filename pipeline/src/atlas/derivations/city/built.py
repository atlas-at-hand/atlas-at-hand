"""When the ground outside the old towns was built on, from satellites (GHS-BUILT-S), one share per hectare and five years."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height

# What stood in 1975 and lay outside every town drawn by hand came after this year.
FIRST = 1955


def cells(raster: str, east: np.ndarray, north: np.ndarray) -> np.ndarray:
    """The value of the cell that each place lies in."""
    with rasterio.open(raster) as source:
        cell = ~source.transform
        column = np.floor(cell.a * east + cell.b * north + cell.c).astype(int)
        row = np.floor(cell.d * east + cell.e * north + cell.f).astype(int)
        return source.read(1)[row, column].astype(float)


def heights(data_dir: Path, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """For each place, how high the houses of its hectare were in 2018 on average, in metres, or 0."""
    lon, lat = place.to_globe(x, y)
    east, north = (np.array(v) for v in transform("EPSG:4326", ghsl_height.CRS, lon, lat))
    lock = city.lock(ghsl_height.SOURCE_ID)
    values = by_tile(east, north, lambda tile: ghsl_built.raster(raw_path(data_dir, lock.get(ghsl_height.name(tile)).sha256), ghsl_height.name(tile)))
    return np.where(values == ghsl_height.NODATA, 0, values)


def by_tile(east: np.ndarray, north: np.ndarray, raster) -> np.ndarray:
    """The value of the cell that each place lies in, from the tile that holds it. Most cities lie in one tile, and St
    Petersburg in two."""
    tiles = np.array([ghsl_built.tile_of(e, n) for e, n in zip(east.tolist(), north.tolist(), strict=True)])
    out = np.zeros(len(east))
    for tile in np.unique(tiles).tolist():
        inside = tiles == tile
        out[inside] = cells(raster(tile), east[inside], north[inside])
    return out


def shares(data_dir: Path, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """For each place and each of the epochs, how many square metres of its hectare were built on."""
    lon, lat = place.to_globe(x, y)
    east, north = (np.array(v) for v in transform("EPSG:4326", ghsl_built.CRS, lon, lat))
    lock, out = city.lock(ghsl_built.SOURCE_ID), []
    for epoch in ghsl_built.EPOCHS:
        values = by_tile(east, north, lambda tile, epoch=epoch: ghsl_built.raster(raw_path(data_dir, lock.get(ghsl_built.name(epoch, tile)).sha256), ghsl_built.name(epoch, tile)))
        out.append(np.where(values == ghsl_built.NODATA, 0, values))
    return np.maximum.accumulate(np.array(out), axis=0).T


def years(built: np.ndarray, throws: np.ndarray) -> np.ndarray:
    """A year for each building, so that those of a hectare share out over the years as its built ground grew."""
    epochs = np.array(ghsl_built.EPOCHS)
    out = np.empty(len(built), int)
    for i, (row, throw) in enumerate(zip(built, throws, strict=True)):
        if row[-1] <= 0:
            out[i] = 1990 + int(throw * 25)
            continue
        at = throw * row[-1]
        if at <= row[0]:
            # Cities grew faster every year.
            out[i] = FIRST + int((epochs[0] - FIRST) * (at / row[0]) ** 0.6)
        else:
            out[i] = int(np.interp(at, row, epochs))
    return out
