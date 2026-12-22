"""The bare ground of Uxmal, on a plain at the foot of the Puuc hills, under a low dry forest.

Copernicus measured the tops of the trees and the ruins. Low heights within some 200 metres of a place are taken as its ground
(`bare`). In the hills in the south, whose cones are not much wider than that, this would shave their tops off, so the ground
lies nowhere more than `CANOPY` metres below the smoothed surface. In the great ruins (`ruins` in content/uxmal/geography.yaml) it
may, because pyramids stand there. The terraces and ponds are then set by hand.

The ground can be wrong by a few metres, and the hills are smoother than they are.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage

from atlas.derivations.city import ground, place

# The part of the heights that lies below the ground's own, how wide around a place they are taken, and how much the result is
# smoothed, in metres. The second numbers are for the great ruins.
LOWEST, WIDE, SMOOTH = 18, (210.0, 420.0), (45.0, 90.0)
# The forest is hardly ever higher than this, in metres.
CANOPY = 8.0
# Around the ruins the two kinds of ground pass into each other over this many metres.
EDGE = 120.0


def lows(surface: np.ndarray, step: float, wide: float, smooth: float) -> np.ndarray:
    """The low heights around each cell, from every other cell where the cells are fine."""
    skip = max(1, int(16 // step))
    few = ndimage.uniform_filter(surface, skip, mode="nearest")[::skip, ::skip]
    low = ndimage.percentile_filter(few, LOWEST, size=max(3, round(wide / step / skip)), mode="nearest")
    low = ndimage.gaussian_filter(low, smooth / step / skip, mode="nearest")
    rows, columns = np.mgrid[: surface.shape[0], : surface.shape[1]]
    return ndimage.map_coordinates(low, [(rows - (skip - 1) / 2) / skip, (columns - (skip - 1) / 2) / skip], order=1, mode="nearest")


def bare(surface: ground.Ground, ruins: list[shapely.Geometry]) -> tuple[ground.Ground, np.ndarray]:
    """The ground without trees and ruins, and the share of each cell of the whole that is dry land, which here is all of it."""
    grids = []
    for grid, half in ((surface.all, place.HALF), (surface.inner, place.INNER)):
        step = 2 * half / grid.shape[0]
        hills = np.maximum(lows(grid, step, WIDE[0], SMOOTH[0]), ndimage.gaussian_filter(grid, 30 / step, mode="nearest") - CANOPY)
        plain = lows(grid, step, WIDE[1], SMOOTH[1])
        x, y = ground.centres(half, grid.shape[0])
        away = shapely.distance(shapely.union_all(ruins), shapely.points(x, y)).reshape(grid.shape)
        share = np.clip(1 - away / EDGE, 0, 1)
        grids.append((hills * (1 - share) + plain * share).astype(grid.dtype))
    return ground.Ground(*grids), np.ones(surface.all.shape, "float32")
