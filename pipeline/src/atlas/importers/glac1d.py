"""GLAC-1D, PMIP4 distribution.

One netCDF file holds all 261 slices of HDC (surface, or bathymetry over open
ocean), HDCB (as HDC, but the base of floating ice under shelves) and ICEM (ice
fraction). Ice thickness HGLOBH is in a separate netCDF-4 file on a finer grid.
Neither file has units attributes. Quirks are in the source-import skill.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
import xarray as xr
from affine import Affine

from atlas.fetch import Download

SOURCE_ID = "glac-1d-pmip4"
TOPO_FILE = "TOPicemsk.GLACD26kN9894GE90227A6005GGrBgic.nc"
THICKNESS_FILE = "GLAC1DHiceF26.nc"
_SHARE = "https://sharebox.lsce.ipsl.fr/index.php/s/yfuUw91ruuJXroC/download?path=%2F&files="

DOWNLOADS = [
    Download(TOPO_FILE, _SHARE + TOPO_FILE, "e8be8847a4dabd0a446682d51f6d77c3"),
    Download(THICKNESS_FILE, _SHARE + THICKNESS_FILE, "74bf007ae6d7deb53cccb13feeea4ab6"),
]

# Ice fraction at or above which a cell counts as ice. ICEM is fractional and no
# document recommends a threshold, so the atlas uses a majority rule.
ICE_THRESHOLD = 0.5


@dataclass(frozen=True)
class Slice:
    age_ka: float
    # Cell centres: latitude ascending, longitude 0.5 to 359.5.
    lat: np.ndarray
    lon: np.ndarray
    hdc: np.ndarray
    hdcb: np.ndarray
    icem: np.ndarray


def ages(path: Path) -> list[float]:
    """Slice ages in ka BP, in file order. The time axis runs from -26 to 0 ka."""
    with xr.open_dataset(path, engine="scipy", decode_times=False) as ds:
        return [round(-float(t), 1) + 0.0 for t in ds["T122KP11"].values]


def read_slice(path: Path, index: int) -> Slice:
    with xr.open_dataset(path, engine="scipy", decode_times=False) as ds:
        time = float(ds["T122KP11"].values[index])
        pick = {"T122KP11": index}
        return Slice(
            age_ka=round(-time, 1) + 0.0,
            lat=ds["YLATGLOBP5"].values.astype("float64"),
            lon=ds["XLONGLOB1"].values.astype("float64"),
            hdc=ds["HDC"].isel(pick).values.astype("float32"),
            hdcb=ds["HDCB"].isel(pick).values.astype("float32"),
            icem=ds["ICEM"].isel(pick).values.astype("float32"),
        )


def read_thickness(path: Path, index: int) -> tuple[np.ndarray, Affine]:
    """HGLOBH for one slice as a north-up grid from -180, with its transform.

    GDAL flips the south-to-north rows and places the 180.25 to 539.75 longitudes
    from -180, so the grid needs no further rolling.
    """
    with rasterio.open(f"netcdf:{path}:HGLOBH") as dataset:
        if not dataset.transform.almost_equals(Affine(0.5, 0, -180, 0, -0.25, 90), precision=1e-9):
            raise ValueError(f"unexpected HGLOBH grid {dataset.transform}")
        grid = dataset.read(index + 1).astype("float32")
        fill = dataset.nodata
    if fill is not None:
        grid[grid == fill] = 0
    return grid, Affine(0.5, 0, -180, 0, -0.25, 90)
