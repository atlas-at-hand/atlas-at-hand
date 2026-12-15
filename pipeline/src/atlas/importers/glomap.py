"""GLOMAP, the ocean surface at the Last Glacial Maximum: sea-ice fraction by month.

Quirks are in the source-import skill.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio

from atlas.fetch import Download

SOURCE_ID = "glomap-2021"
FILE = "glomap_v08_nsst_fice.nc"
DOWNLOADS = [Download(FILE, f"https://download.pangaea.de/dataset/923262/files/{FILE}", None)]
# The middle of the interval the climatology stands for, 23,000 to 19,000 years before present.
AGE_KA = 21.0


@dataclass(frozen=True)
class Month:
    # Cell centres: latitude ascending, longitude 0.5 to 359.5.
    lat: np.ndarray
    lon: np.ndarray
    # 0 to 1, continued over land.
    fraction: np.ndarray
    # Where the source has sea.
    sea: np.ndarray


def read_month(path: Path, month: int) -> Month:
    """A month's sea ice, January as 1."""
    with rasterio.open(f"netcdf:{path}:fice_lgm_extrap") as dataset:
        if (dataset.count, dataset.shape) != (12, (180, 360)) or tuple(dataset.transform)[:6] != (1, 0, 0, 0, -1, 90):
            raise ValueError("fice_lgm_extrap must hold 12 months on a 1-degree grid from 90 N and 0 E")
        fraction = dataset.read(month)
    with rasterio.open(f"netcdf:{path}:fice_lgm") as dataset:
        # 1 is open water, 2 is ice (a fraction of one half or more), and land has no value.
        sea = dataset.read(month) < 1e19
    return Month(lat=np.arange(180) - 89.5, lon=np.arange(360) + 0.5, fraction=fraction[::-1], sea=sea[::-1])
