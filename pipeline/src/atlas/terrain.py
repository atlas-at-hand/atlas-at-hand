"""Paleo-terrain by the anomaly method: GEBCO plus a reconstruction's change since present.

elevation(t) = base + [Topo(t) - Topo(0)], all relative to the slice's own sea level.

ICE-6G_C's Topo is the ice surface on grounded ice and the sea floor under floating
ice. The base must mean the same thing, so it is GEBCO's ice-surface grid, except
where the model has floating ice at present, where it is GEBCO's sub-ice grid.
The result is the top solid or grounded-ice surface. Floating ice is drawn by the
ice layer on top. Bedrock under ice needs the 1-degree ice thickness and is a
separate product.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.io import MemoryFile
from rasterio.shutil import copy as rio_copy

from atlas.fetch import SourceLock, raw_path
from atlas.regrid import bilinear_periodic, block_mean, cell_centres

GEBCO_SOURCE_ID = "gebco-2026"
# GEBCO's 15 arc-second grid averaged over 8 x 8 cells.
GEBCO_FACTOR = 8
GEBCO_GRIDS = {"surface": "GEBCO_2026.nc", "sub_ice": "GEBCO_2026_sub_ice.nc"}


def write_float_cog(path: Path, grid: np.ndarray, transform: Affine, tags: dict[str, str], dtype: str) -> None:
    """Write a global EPSG:4326 grid. int16 grids round to whole metres, with -32768 as nodata."""
    nodata = -32768 if dtype == "int16" else np.nan
    data = grid
    if dtype == "int16":
        data = np.where(np.isfinite(grid), np.clip(np.rint(grid), -32767, 32767), nodata).astype("int16")
    profile = {
        "driver": "GTiff", "dtype": dtype, "count": 1, "nodata": nodata,
        "width": grid.shape[1], "height": grid.shape[0], "crs": "EPSG:4326", "transform": transform,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with MemoryFile() as memory:
        with memory.open(**profile) as dataset:
            dataset.write(data.astype(dtype, copy=False), 1)
            dataset.update_tags(**tags)
        with memory.open() as dataset:
            rio_copy(dataset, path, driver="COG", compress="DEFLATE", predictor=2, BIGTIFF="IF_SAFER")


def gebco_bases(lock: SourceLock, data_dir: Path) -> dict[str, tuple[np.ndarray, Affine]]:
    """GEBCO's ice-surface and sub-ice grids averaged to 2 arc-minutes, cached under derived/."""
    out = {}
    for key, name in GEBCO_GRIDS.items():
        file = lock.get(name)
        cache = data_dir / "derived" / GEBCO_SOURCE_ID / f"{key}.2arcmin.tif"
        if cache.exists():
            with rasterio.open(cache) as dataset:
                if dataset.tags().get("source_sha256") == file.sha256:
                    out[key] = (dataset.read(1), dataset.transform)
                    continue
        with rasterio.open(f"netcdf:{raw_path(data_dir, file.sha256)}:elevation") as dataset:
            if not dataset.transform.almost_equals(Affine(1 / 240, 0, -180, 0, -1 / 240, 90), precision=1e-9):
                raise ValueError(f"{name} is not the expected north-up 15 arc-second global grid")
            grid, _ = block_mean(dataset, GEBCO_FACTOR)
            # The file's origin drifts from 90 by a rounding error, so use the exact grid.
            transform = Affine(GEBCO_FACTOR / 240, 0, -180, 0, -GEBCO_FACTOR / 240, 90)
        write_float_cog(cache, grid, transform, {
            "source_id": GEBCO_SOURCE_ID, "source_file": name, "source_sha256": file.sha256,
            "method": f"mean of {GEBCO_FACTOR}x{GEBCO_FACTOR} cells", "units": "m above mean sea level",
        }, "float32")
        out[key] = (grid, transform)
    return out


def delta_on_grid(
    topo: np.ndarray, topo_present: np.ndarray, lat: np.ndarray, lon_west: np.ndarray, shape: tuple[int, int],
) -> np.ndarray:
    """Topo(t) - Topo(0) on the model grid, interpolated bilinearly to a north-up global grid.

    Model longitudes are cell west edges (see surface.to_north_up), so the
    interpolation uses their cell centres.
    """
    height, width = shape
    delta = (topo - topo_present).astype(np.float32)
    lon_centres = lon_west + 180 / len(lon_west)
    target_lat = cell_centres(height, 90, -180 / height)
    target_lon = cell_centres(width, -180, 360 / width)
    return bilinear_periodic(delta, lat, lon_centres, target_lat, target_lon)


def upsample_nearest(grid: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """Repeat each cell of a global grid to fill a finer global grid with a whole-number ratio."""
    rows, cols = shape[0] // grid.shape[0], shape[1] // grid.shape[1]
    if (grid.shape[0] * rows, grid.shape[1] * cols) != shape:
        raise ValueError(f"{grid.shape} does not divide {shape}")
    return np.repeat(np.repeat(grid, rows, axis=0), cols, axis=1)


def paleo_elevation(
    surface: np.ndarray, sub_ice: np.ndarray, floating_present: np.ndarray, delta: np.ndarray,
) -> np.ndarray:
    base = np.where(floating_present, sub_ice, surface)
    return (base + delta).astype(np.float32)
