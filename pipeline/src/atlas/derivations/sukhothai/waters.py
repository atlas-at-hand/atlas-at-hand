"""The bare ground of Sukhothai with its rivers, moats, ponds and dams a little below their banks.

The waters of each time are read as Ayutthaya's are (ayutthaya/waters.py). terrain.bare() is given no water, as it would put it at the level
of the sea. The plain falls some 30 metres from the hills to the Yom, so a moat as long as a side of the city cannot be level: a pond or a
lake lies level, and long water follows the ground beside it.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place

# Metres below the ground around it: of a pond or a moat, and of a river as wide as `WIDE` metres.
SHALLOW, DEEP, WIDE = 1.2, 3.0, 24.0
# A pond or a lake is no longer than this many times its width, and at least so many square metres; the rest runs with the ground.
ROUND, LAKE = 4.0, 1500.0


def relief(bare: ground.Ground, water: BaseGeometry) -> ground.Ground:
    """The ground with all water of every age below it."""
    parts = [p for p in place.polygons(water) if p.area > 60]
    lakes = [p for p in parts if p.area > LAKE and _level(p)]
    wide = [p.buffer(-WIDE / 2).buffer(WIDE / 2) for p in parts if p not in lakes]
    grids = []
    for grid, half, middle in ((bare.all, place.HALF, (0.0, 0.0)), (bare.inner, place.INNER, bare.fine)):
        cells = grid.shape[0]
        step = 2 * half / cells
        transform = Affine(step, 0, middle[0] - half, 0, -step, middle[1] + half)

        def drawn(shapes: list, numbered: bool = False, transform=transform, cells=cells) -> np.ndarray:
            rows = [(p, i + 1 if numbered else 1) for i, p in enumerate(shapes) if not p.is_empty]
            return rasterize(rows, out_shape=(cells, cells), transform=transform, dtype="int32") if rows else np.zeros((cells, cells), "int32")

        wet, river = drawn(parts) > 0, drawn(wide) > 0
        out = grid - np.where(river, DEEP, np.where(wet, SHALLOW, 0.0))
        labels = drawn(lakes, numbered=True)
        found = np.unique(labels[labels > 0])
        if len(found):
            levels = np.zeros(len(lakes) + 1)
            # The lower part of the ground a lake covers is the lake itself, as the model of heights saw it.
            levels[found] = [np.percentile(v, 30) for v in (grid[labels == i] for i in found)]
            out = np.where(labels > 0, levels[labels] - 0.8, out)
        # Banks slope, where the grid is fine enough to show it.
        soft = ndimage.gaussian_filter(out, 0.7)
        grids.append(np.where(ndimage.binary_dilation(wet), np.minimum(soft, grid), out))
    return ground.Ground(*grids, bare.fine)


def _level(shape: shapely.Polygon) -> bool:
    box = np.array(shape.minimum_rotated_rectangle.exterior.coords)
    sides = sorted(float(np.hypot(*(box[i + 1] - box[i]))) for i in range(2))
    # A ring of water around a temple is as long as its box is wide, but fills little of it.
    return sides[1] < ROUND * max(sides[0], 1.0) and shapely.Polygon(shape.exterior).area < 2.2 * shape.area and shape.area > 0.3 * sides[0] * sides[1]
