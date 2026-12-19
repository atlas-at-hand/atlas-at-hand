"""The bare ground of the Angkor plain, under its forest, and where the forest stands today.

Copernicus measured the tops of the trees. city/terrain.py finds the ground between houses, but the forest of Angkor
Thom, Ta Prohm and Preah Khan is kilometres wide and its trees stand 20 to 40 metres high, so there the model of the
surface lies far above the ground. The plain itself is nearly flat, rising about a metre in each kilometre from the lake
to the north-east. So the plain is taken from the lowest cells within a few kilometres, where rice fields, roads and
water lie open, and what stands over it across more than `WIDE` metres in every direction is forest, which is taken
away. The banks of the barays and moats, the temples' terraces and the house mounds are narrower and stay. On the hills
drawn by hand in `hills`, such as Phnom Bakheng, nothing is taken away but the trees' height in the forest around them.

Water lies level: each lake, moat or pond at the height of its lower shore cells.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage

from atlas.derivations.city import ground, place

# Metres around a place within which some ground lies open, and the share of the lowest cells there that are taken to be it.
PLAIN, LOWEST = 3000.0, 4
# The forest is wider than this in every direction, in metres; banks and terraces are narrower.
WIDE = 300.0
# Where the trees stand at least this many metres over the ground, there is forest today.
CANOPY = 4.0


def bare(surface: ground.Ground, rough: ground.Ground, hills: list, waters: list) -> tuple[ground.Ground, ground.Ground]:
    """The ground, and how high the forest stands over it, on both grids. `rough` is city/terrain.py's ground, and `waters`
    every lake of every age, each made level."""
    grids, forest = [], []
    hill = shapely.union_all(hills)
    for grid, low, half in ((surface.all, rough.all, place.HALF), (surface.inner, rough.inner, place.INNER)):
        step = 2 * half / grid.shape[0]
        # The lowest cells of the big grid, on the small one too, as the plain is wider than it.
        source, source_half = (surface.all, place.HALF)
        skip = max(1, round(100 / (2 * source_half / source.shape[0])))
        lows = ndimage.percentile_filter(source[::skip, ::skip], LOWEST, size=max(3, round(PLAIN / (2 * source_half / source.shape[0]) / skip)))
        plain = ndimage.gaussian_filter(ndimage.zoom(lows, np.array(source.shape) / np.array(lows.shape), order=1), 500 / (2 * source_half / source.shape[0]))
        if half != source_half:
            plain = _resample(plain, source_half, half, grid.shape[0])
        over = np.maximum(low - plain, 0)
        reach = max(1, round(WIDE / step))
        disk = np.hypot(*np.mgrid[-reach:reach + 1, -reach:reach + 1]) <= reach
        # A coarser grid is enough to find what is wide, and much faster.
        thin = max(1, reach // 8)
        trees = ndimage.grey_opening(over[::thin, ::thin], footprint=disk[::thin, ::thin])
        trees = ndimage.zoom(trees, np.array(grid.shape) / np.array(trees.shape), order=1)
        trees = ndimage.gaussian_filter(trees, max(1.0, 60 / step))
        x, y = ground.centres(half, grid.shape[0])
        on_hill = shapely.contains_xy(hill, x.ravel(), y.ravel()).reshape(grid.shape)
        # On a hill the forest is as high as around it.
        around = ndimage.grey_closing(np.where(on_hill, 0, trees), size=reach * 2 + 1)
        canopy = np.where(on_hill, np.minimum(around, np.maximum(grid - low, 0) + 8), trees)
        out = low - canopy
        # Each lake, moat and pond on its own, numbered, and level at the median of its cells.
        parts = [p for shape in waters for p in place.polygons(shape) if p.area > step * step]
        if parts:
            transform = Affine(step, 0, -half, 0, -step, half)
            labels = rasterize([(p, i + 1) for i, p in enumerate(parts)], out_shape=grid.shape, transform=transform, all_touched=False, dtype="int32")
            found = np.unique(labels[labels > 0])
            levels = np.zeros(len(parts) + 1)
            levels[found] = ndimage.median(out, labels, found)
            out = np.where(labels > 0, levels[labels], out)
        grids.append(out)
        forest.append(canopy)
    return ground.Ground(*grids), ground.Ground(*forest)


def _resample(grid: np.ndarray, half: float, to_half: float, cells: int) -> np.ndarray:
    """The values of a grid over 2 * half metres at the cell centres of a finer one over 2 * to_half."""
    x, y = ground.centres(to_half, cells)
    cell = 2 * half / grid.shape[0]
    return ndimage.map_coordinates(grid, [(half - y) / cell - 0.5, (x + half) / cell - 0.5], order=1, mode="nearest")


def forest(canopy: ground.Ground, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Whether the forest stands at each place today."""
    return canopy.at(x, y) >= CANOPY
