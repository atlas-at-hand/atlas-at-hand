"""The bare ground of old Merv, without its ramparts.

The model of heights has the ramparts as hills, but they were walls first and came later than the first year, so they are
taken out of the ground here and drawn as lines of their own time. The mounds of houses inside them stay at all dates,
as nobody knows how high they were in each century.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage

from atlas.derivations.city import ground, place

# The ramparts that stand out of the ground, by the start of their names, and the metres to each side of their line that they take.
RAMPARTS = {"Rampart of Erk Kala": 62.0, "Rampart of Gyaur Kala": 48.0, "Bank of the walls of Sultan Kala": 26.0, "Bank of the suburb": 24.0,
            "Bank of the walls of Shahriyar": 24.0, "Bank of the walls of Abdullah": 34.0}
# Water lies this many metres below its banks.
BELOW = 1.4


def ramparts(geography: dict) -> shapely.Geometry:
    out = []
    for wall in geography["walls"]:
        reach = next((r for name, r in RAMPARTS.items() if wall["name"].startswith(name)), None)
        if reach:
            out += [place.line(part).buffer(reach) for part in wall.get("parts") or [wall["points"]]]
    # The gates were gaps in the ramparts, whose ends slope into them.
    return shapely.union_all(out).buffer(22).buffer(-22)


def without(heights: ground.Ground, hidden: shapely.Geometry) -> ground.Ground:
    """The ground with the hidden cells filled from around them, so that it runs on smoothly under a rampart."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        inside = shapely.contains_xy(hidden, x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(filled(grid, inside))
    return ground.Ground(*grids)


def filled(grid: np.ndarray, hidden: np.ndarray) -> np.ndarray:
    """Hidden cells get the mean of the known ones around them, the near ones counting most."""
    if not hidden.any():
        return grid
    known = (~hidden).astype(float)
    total, weight = np.zeros_like(grid), np.zeros_like(grid)
    # Wider and wider means, each counting much less, so that the middle of a broad rampart has a value too.
    for sigma, share in ((2, 1.0), (4, 1e-2), (8, 1e-4), (16, 1e-6), (32, 1e-8)):
        total += share * ndimage.gaussian_filter(grid * known, sigma, mode="nearest")
        weight += share * ndimage.gaussian_filter(known, sigma, mode="nearest")
    soft = total / np.maximum(weight, 1e-30)
    out = np.where(hidden, soft, grid)
    return np.where(hidden, ndimage.gaussian_filter(out, 1.5, mode="nearest"), out)


def lowered(heights: ground.Ground, water: shapely.Geometry) -> ground.Ground:
    """The ground a little lower where water runs in any age. An old canal becomes a dry ditch after its time."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, grid - BELOW, grid))
    return ground.Ground(*grids)
