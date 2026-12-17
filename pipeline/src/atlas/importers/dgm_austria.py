"""The bare ground of Austria every 10 metres (Digitales Geländemodell of the Austrian states, geoland.at), one GeoTIFF in a zip file."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.windows import from_bounds

from atlas.fetch import Download

SOURCE_ID = "dgm-austria-10m"
FILE = "ogd-10m-at.zip"
CRS = "EPSG:31287"
STEP = 10
_INSIDE = "dhm_at_lamb_10m_2018.tif"
DOWNLOADS = [Download(FILE, f"https://gis.ktn.gv.at/OGD/Geographie_Planung/{FILE}", None)]


def window(path: Path, west: float, south: float, east: float, north: float) -> tuple[np.ndarray, Affine]:
    """Heights inside a box of the file's CRS, north-up, with NaN where the file has none. The stored name has no ending,
    so GDAL is told that it is a zip file."""
    with rasterio.open(f"/vsizip/{{{path}}}/{_INSIDE}") as source:
        part = from_bounds(west, south, east, north, source.transform).round_offsets().round_lengths()
        data = source.read(1, window=part).astype(float)
        data[(data < -1000) | (data > 9000)] = np.nan
        return data, source.window_transform(part)
