"""When the ground outside the old towns was built on, from satellites (GHS-BUILT-S), one share per hectare and five years."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.fetch import raw_path
from atlas.importers import ghsl_built

# What stood in 1975 and lay outside every town drawn by hand came after this year.
FIRST = 1955


def shares(data_dir: Path, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """For each place and each of the epochs, how many square metres of its hectare were built on."""
    lon, lat = place.to_globe(x, y)
    east, north = (np.array(v) for v in transform("EPSG:4326", ghsl_built.CRS, lon, lat))
    lock, out = city.lock(ghsl_built.SOURCE_ID), []
    for epoch in ghsl_built.EPOCHS:
        with rasterio.open(ghsl_built.raster(raw_path(data_dir, lock.get(ghsl_built.name(epoch)).sha256), epoch)) as source:
            cell = ~source.transform
            column = np.floor(cell.a * east + cell.b * north + cell.c).astype(int)
            row = np.floor(cell.d * east + cell.e * north + cell.f).astype(int)
            values = source.read(1)[row, column].astype(float)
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
            # Istanbul grew faster every year.
            out[i] = FIRST + int((epochs[0] - FIRST) * (at / row[0]) ** 0.6)
        else:
            out[i] = int(np.interp(at, row, epochs))
    return out
