"""The bare ground of Edinburgh every half metre (LiDAR for Scotland Phase 5), one GeoTIFF per square of 5 km.

The four quarters of the 10 km square NT27 hold the Old Town, the New Town, Leith and Arthur's Seat. The Scottish
Government keeps them on Amazon's servers as cloud-optimised GeoTIFFs with overviews, so a coarser copy reads fast.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.enums import Resampling

from atlas.fetch import Download

SOURCE_ID = "scottish-lidar-phase-5-dtm"
CRS = "EPSG:27700"
SQUARES = ("NT27NW", "NT27NE", "NT27SW", "NT27SE")
_URL = "https://srsp-open-data.s3.eu-west-2.amazonaws.com/lidar/phase-5/dtm/27700/gridded"
# The servers give no md5 for files sent in parts, so the lock holds the first download's SHA-256 only.
DOWNLOADS = [Download(f"{s}_50CM_DTM_PHASE5.tif", f"{_URL}/{s}_50CM_DTM_PHASE5.tif", None) for s in SQUARES]


def read(path: Path, step: float) -> tuple[np.ndarray, Affine]:
    """One square as heights every `step` metres, the mean of the cells in each, with NaN where it has none."""
    with rasterio.open(path) as source:
        factor = round(step / source.res[0])
        data = source.read(1, out_shape=(source.height // factor, source.width // factor), resampling=Resampling.average, masked=True)
        transform = source.transform * Affine.scale(factor)
    return np.ma.filled(data.astype(float), np.nan), transform
