"""Regridding for global geographic grids.

Atlas grids are north-up, start at -180 longitude, and cover the globe with
cell edges at multiples of the cell size.
"""

from __future__ import annotations

import numpy as np
import rasterio
from affine import Affine
from rasterio.windows import Window


def block_mean(dataset: rasterio.io.DatasetReader, factor: int, rows_per_read: int = 4800) -> tuple[np.ndarray, Affine]:
    """Average factor x factor blocks of a global north-up grid, reading in strips.

    Nodata cells are left out of each block's mean. A block with no valid cell
    becomes NaN.
    """
    height, width = dataset.height, dataset.width
    if height % factor or width % factor or rows_per_read % factor:
        raise ValueError(f"grid {width}x{height} does not divide into {factor}x{factor} blocks")
    out = np.empty((height // factor, width // factor), dtype=np.float32)
    nodata = dataset.nodata
    for row in range(0, height, rows_per_read):
        rows = min(rows_per_read, height - row)
        strip = dataset.read(1, window=Window(0, row, width, rows)).astype(np.float32)
        if nodata is not None:
            strip[strip == nodata] = np.nan
        blocks = strip.reshape(rows // factor, factor, width // factor, factor)
        with np.errstate(invalid="ignore"):
            out[row // factor:(row + rows) // factor] = np.nanmean(blocks, axis=(1, 3))
    return out, dataset.transform @ Affine.scale(factor)


def cell_centres(size: int, start: float, step: float) -> np.ndarray:
    return start + (np.arange(size) + 0.5) * step


def _axis_weights(source: np.ndarray, target: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Lower neighbour index and weight of the upper neighbour, clamped at the ends."""
    index = np.clip(np.searchsorted(source, target) - 1, 0, len(source) - 2)
    weight = np.clip((target - source[index]) / (source[index + 1] - source[index]), 0, 1)
    return index, weight


def bilinear_periodic(
    grid: np.ndarray,
    lat: np.ndarray,
    lon: np.ndarray,
    target_lat: np.ndarray,
    target_lon: np.ndarray,
) -> np.ndarray:
    """Bilinear interpolation from a global grid of cell centres to target centres.

    `lat` ascends. `lon` ascends within [0, 360) and wraps round the globe.
    Targets beyond the outermost latitude take the outermost row's value.
    """
    if np.any(np.diff(lat) <= 0) or np.any(np.diff(lon) <= 0):
        raise ValueError("source coordinates must ascend")
    lon_wrapped = np.concatenate(([lon[-1] - 360], lon, [lon[0] + 360]))
    grid_wrapped = np.concatenate((grid[:, -1:], grid, grid[:, :1]), axis=1)

    row, row_weight = _axis_weights(lat, target_lat)
    rows = grid_wrapped[row] * (1 - row_weight)[:, None] + grid_wrapped[row + 1] * row_weight[:, None]
    col, col_weight = _axis_weights(lon_wrapped, np.mod(target_lon, 360))
    out = rows[:, col] * (1 - col_weight) + rows[:, col + 1] * col_weight
    return out.astype(np.float32)


def bilinear_points(grid: np.ndarray, lat: np.ndarray, lon: np.ndarray,
                    point_lat: np.ndarray, point_lon: np.ndarray) -> np.ndarray:
    """Bilinear values at scattered points from a global grid of cell centres.

    Same conventions as bilinear_periodic, but one value per (lat, lon) pair
    rather than a grid of all combinations. `grid` may carry leading axes, such
    as time, and the result keeps them: (..., points).
    """
    lon_wrapped = np.concatenate(([lon[-1] - 360], lon, [lon[0] + 360]))
    grid_wrapped = np.concatenate((grid[..., -1:], grid, grid[..., :1]), axis=-1)
    row, row_weight = _axis_weights(lat, np.asarray(point_lat, dtype=float))
    col, col_weight = _axis_weights(lon_wrapped, np.mod(np.asarray(point_lon, dtype=float), 360))
    top = grid_wrapped[..., row, col] * (1 - col_weight) + grid_wrapped[..., row, col + 1] * col_weight
    bottom = grid_wrapped[..., row + 1, col] * (1 - col_weight) + grid_wrapped[..., row + 1, col + 1] * col_weight
    return top * (1 - row_weight) + bottom * row_weight
