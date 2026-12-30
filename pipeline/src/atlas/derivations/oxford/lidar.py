"""The bare ground of Oxford and the heights of its roofs, from England's laser survey (importers/ea_lidar.py)."""

from __future__ import annotations

from functools import cache
from pathlib import Path

import numpy as np
import shapely
from affine import Affine
from rasterio.features import rasterize
from rasterio.warp import transform
from scipy import ndimage

from atlas.derivations import city
from atlas.derivations.city import ground, place
from atlas.fetch import raw_path
from atlas.importers import ea_lidar

# Heights above the ground that count as a roof, in metres: a hedge is lower, and what is higher is an error of the measuring.
ROOFS = (1.8, 75.0)
# How many cells of the survey make one for the ground, whose own cells are 6 metres wide.
BLOCK = 3


@cache
def grid(data_dir: Path, product: str) -> tuple[np.ndarray, Affine]:
    lock = city.lock(ea_lidar.SOURCE_ID)
    return ea_lidar.mosaic(lambda name: raw_path(data_dir, lock.get(name).sha256), product, ea_lidar.OXFORD)


def bare(data_dir: Path) -> ground.Ground:
    """The ground without houses, trees and bridges. Cells without a height, such as water that did not send the light back, take the nearest."""
    fine, at = grid(data_dir, ea_lidar.GROUND)
    rows, columns = (n // BLOCK for n in fine.shape)
    blocks = fine[:rows * BLOCK, :columns * BLOCK].reshape(rows, BLOCK, columns, BLOCK)
    known = np.isfinite(blocks).sum((1, 3))
    heights = np.where(known > 0, np.nansum(blocks, axis=(1, 3)) / np.maximum(known, 1), np.nan)
    missing = np.isnan(heights)
    if missing.any():
        row, column = ndimage.distance_transform_edt(missing, return_distances=False, return_indices=True)
        heights = heights[row, column]
    return ground.heights([ground.Raster(heights.astype(float), at * Affine.scale(BLOCK), ea_lidar.CRS, ea_lidar.STEP * BLOCK)])


def roofs(shapes: list[shapely.Polygon], data_dir: Path) -> np.ndarray:
    """The height above the ground of each outline's ridge, of its eaves and of its highest point, in metres, or NaN where the survey
    saw no roof. Outlines are on the city's plane."""
    low, at = grid(data_dir, ea_lidar.GROUND)
    over = grid(data_dir, ea_lidar.SURFACE)[0] - low
    # The two grids are large, and nothing after this needs them.
    grid.cache_clear()
    corners = shapely.get_coordinates(np.array(shapes, object))
    lon, lat = place.to_globe(corners[:, 0], corners[:, 1])
    moved = shapely.set_coordinates(np.array(shapes, object).copy(), np.column_stack(transform("EPSG:4326", ea_lidar.CRS, lon, lat)))
    cells = rasterize(((s, i + 1) for i, s in enumerate(moved)), out=np.zeros(over.shape, np.int32), transform=at)
    rows, columns = np.nonzero(cells)
    heights, owner = over[rows, columns], cells[rows, columns] - 1
    good = np.isfinite(heights) & (heights > ROOFS[0]) & (heights < ROOFS[1])
    heights, owner = heights[good], owner[good]
    order = np.lexsort((heights, owner))
    heights, owner = heights[order], owner[order]
    out = np.full((len(shapes), 3), np.nan)
    for i, first, many in zip(*(v.tolist() for v in np.unique(owner, return_index=True, return_counts=True)), strict=True):
        part = heights[first:first + many]
        out[i] = part[min(many - 1, int(many * 0.92))], part[int(many * 0.2)], part[-1]
    return out
