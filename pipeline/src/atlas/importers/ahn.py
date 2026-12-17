"""The bare ground of the Netherlands around Amsterdam: AHN5, the national height model, as its grid of 5 metres.

One GeoTIFF per sheet of 5 by 6.25 km, in metres above NAP on the Dutch grid (EPSG:7415, which is EPSG:28992 with NAP
heights). Buildings and water have no height: the files say so with the largest 32-bit float.
"""

from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.merge import merge

from atlas.fetch import Download

SOURCE_ID = "ahn5-dtm-5m"
CRS = "EPSG:28992"
STEP = 5.0
# The sheets that cover 13 km around the Dam.
SHEETS = ("19CZ2", "19DZ1", "19DZ2", "19GZ1", "19GZ2", "19HZ1", "25AN2", "25BN1", "25BN2", "25EN1", "25EN2", "25FN1",
          "25AZ2", "25BZ1", "25BZ2", "25EZ1", "25EZ2", "25FZ1", "25CN2", "25DN1", "25DN2", "25GN1", "25GN2", "25HN1",
          "25CZ2", "25DZ1", "25DZ2", "25GZ1", "25GZ2", "25HZ1", "31AN2", "31BN1", "31BN2", "31EN1", "31EN2", "31FN1")
DOWNLOADS = [Download(f"2023_M5_{sheet}.TIF", f"https://fsn1.your-objectstorage.com/hwh-ahn/AHN5/02b_DTM_5m/2023_M5_{sheet}.TIF", None) for sheet in SHEETS]


def names() -> list[str]:
    return [d.name for d in DOWNLOADS]


def mosaic(paths: list[Path]) -> tuple[np.ndarray, Affine]:
    """All sheets as one grid, north up, with NaN where there is no height."""
    sources = [rasterio.open(p) for p in paths]
    try:
        grid, transform = merge(sources, nodata=np.nan, dtype="float32")
    finally:
        for s in sources:
            s.close()
    grid = grid[0].astype(float)
    grid[(grid > 1e30) | (grid < -1e4)] = np.nan
    return grid, transform
