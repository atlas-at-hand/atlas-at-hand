"""Late Quaternary climate, bioclimate and vegetation (Beyer et al. 2020), by 1,000 years.

Quirks are in the source-import skill.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio

from atlas.fetch import Download

SOURCE_ID = "late-quaternary-environment-4"
FILE = "LateQuaternary_Environment.nc"
DOWNLOADS = [Download(FILE, "https://ndownloader.figshare.com/files/22659026", "d23abb7ce8671433ea36a2cae814ebab")]
SHAPE = (360, 720)
# The file stops at 60 S.
ROWS = 300
SLICES = 72
# Thousands of years before present, for the slices from 22,000 years ago on.
AGES_KA = tuple(range(22, -1, -1))
# Rain in the year and in its driest quarter, leaf area, net primary production,
# and the mean temperature of the warmest and the coldest quarter.
CLIMATE = ("BIO12", "BIO17", "lai", "npp", "BIO10", "BIO11")
WATER, ICE = 0, 28


@dataclass(frozen=True)
class Slice:
    # Rows from 90 N, columns from 180 W, with no value (nan) off the land and south of 60 S.
    climate: np.ndarray
    # 0 is water and 28 ice.
    biome: np.ndarray


def biome_names(path: Path) -> dict[int, str]:
    with rasterio.open(f"netcdf:{path}:biome") as dataset:
        tags = dataset.tags()
    return {int(key.rsplit("_", 1)[1]): name.replace("Evegreen", "Evergreen")
            for key, name in tags.items() if key.startswith("biome#biome_")}


def read_slice(path: Path, age_ka: int) -> Slice:
    if age_ka not in AGES_KA:
        raise ValueError(f"no slice for {age_ka} ka")

    def read(name: str) -> np.ndarray:
        with rasterio.open(f"netcdf:{path}:{name}") as dataset:
            if (dataset.count, dataset.shape) != (SLICES, (ROWS, SHAPE[1])) or tuple(dataset.transform)[:6] != (0.5, 0, -180, 0, -0.5, 90):
                raise ValueError(f"{name} must hold {SLICES} slices on a half-degree grid from 90 N and 180 W")
            values = dataset.read(SLICES - age_ka).astype(np.float32)
        out = np.full(SHAPE, np.nan, np.float32)
        out[:ROWS] = np.where(values < 1e30, values, np.nan)
        return out

    return Slice(climate=np.stack([read(name) for name in CLIMATE], axis=-1),
                 biome=np.nan_to_num(read("biome"), nan=WATER).astype(np.uint8))
