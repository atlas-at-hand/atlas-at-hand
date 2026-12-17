"""Farmland and towns since 10,000 BCE (HYDE 3.3, baseline).

Quirks are in the source-import skill.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio

from atlas.fetch import Download

SOURCE_ID = "hyde-3.3"
CROPLAND, PASTURE, URBAN, IRRIGATED = "cropland.nc", "pasture.nc", "urban_area.nc", "total_irrigated.nc"
# The uses that together make up the land in use. The irrigated land is part of the cropland.
USES = (CROPLAND, PASTURE, URBAN)
DOWNLOADS = [Download(name, f"https://zenodo.org/api/records/23208896/files/{name}/content", md5) for name, md5 in (
    (CROPLAND, "0ed2c2b25fb48776be30bd98a3addc23"),
    (PASTURE, "e832236b93353c67de5c8a1329809e33"),
    (URBAN, "bb882a1b50e80a74b4e98409b6443bec"),
    (IRRIGATED, "ca92dfc98e521cd67c36d6beb4037f0c"),
)]

SHAPE = (2160, 4320)
STEPS = 126
FIRST_YEAR = -10000


def read(path: Path, name: str, year: float) -> np.ndarray:
    """Square kilometres per cell in an astronomical year, on a line between the steps around it. Rows run from 90 N and
    columns from 180 W. Nothing before the first step."""
    with rasterio.open(f"netcdf:{path}:{name.removesuffix('.nc')}") as dataset:
        if (dataset.count, dataset.shape) != (STEPS, SHAPE) or not np.allclose(tuple(dataset.transform)[:6], (1 / 12, 0, -180, 0, -1 / 12, 90)):
            raise ValueError(f"{name} must hold {STEPS} steps on a 5-minute grid from 90 N and 180 W")
        # Days of years without leap days, from the year 1.
        years = [int(days) / 365 + 1 for days in dataset.tags()["NETCDF_DIM_time_VALUES"].strip("{}").split(",")]
        if years[0] != FIRST_YEAR:
            raise ValueError(f"{name} must begin in {FIRST_YEAR}, not in {years[0]}")
        if year < FIRST_YEAR:
            return np.zeros(SHAPE, np.float32)
        after = min(int(np.searchsorted(years, year)), STEPS - 1)
        before = max(after - 1, 0)
        part = float(np.clip((year - years[before]) / (years[after] - years[before]), 0, 1)) if after > before else 1.0
        # Cells off the land hold a large negative number.
        low, high = (np.maximum(dataset.read(step + 1), 0) for step in (before, after))
        return low * (1 - part) + high * part
