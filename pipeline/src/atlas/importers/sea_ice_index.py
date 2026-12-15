"""Sea Ice Index, Version 4: which cells had sea ice in a month.

The atlas takes the month with the least ice in each hemisphere, for the 30 years
of NSIDC's own reference period. Quirks are in the source-import skill.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.crs import CRS

from atlas.fetch import Download

SOURCE_ID = "sea-ice-index-4"
YEARS = range(1981, 2011)
_URL = "https://noaadata.apps.nsidc.org/NOAA/G02135"
# Hemisphere: the month with the least ice, and its folder.
MONTHS = {"N": ("09", "north/monthly/geotiff/09_Sep"), "S": ("02", "south/monthly/geotiff/02_Feb")}


def file_name(hemisphere: str, year: int) -> str:
    return f"{hemisphere}_{year}{MONTHS[hemisphere][0]}_extent_v4.0.tif"


DOWNLOADS = [
    Download(file_name(hemisphere, year), f"{_URL}/{folder}/{file_name(hemisphere, year)}", None)
    for hemisphere, (_, folder) in MONTHS.items() for year in YEARS
]

WATER, ICE, COAST, LAND, MISSING = 0, 1, 253, 254, 255


def read_extent(path: Path) -> tuple[np.ndarray, Affine, CRS]:
    """The codes above, on the hemisphere's polar grid."""
    with rasterio.open(path) as dataset:
        codes = dataset.read(1)
        unknown = set(np.unique(codes)) - {WATER, ICE, COAST, LAND, MISSING}
        if unknown:
            raise ValueError(f"{path.name} has unknown codes {sorted(map(int, unknown))}")
        return codes, dataset.transform, dataset.crs
