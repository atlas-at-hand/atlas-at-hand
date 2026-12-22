"""The bare ground of Chichen Itza, a plain of limestone under a low dry forest.

Copernicus measured the tops of the trees and the ruins. The plain has no hills and no valleys, only sinkholes, so the ground
is taken as the lowest tenth or so of the heights within some hundred metres, smoothed (`plain`). Where the tops of the trees
lie lower than that, there is a sinkhole: a dry one with soil and trees in it (a rejollada) or one that reaches the water (a
cenote), and the ground keeps its dip. The great terrace and the other levelled places, and the two great cenotes with their
cliffs, are then set by hand (content/chichen_itza/geography.yaml).

The plain can be wrong by a few metres, and a sinkhole is drawn less deep than it is, because trees stand in it too.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from atlas.derivations.city import ground, place

# The part of the heights that lies below the ground's own, how wide around a place they are taken, and how much the result is
# smoothed, in metres.
LOWEST, WIDE, SMOOTH = 8, 1500.0, 600.0
# The share of a grid's cells in each direction that are joined for it.
JOINED = 4
# The dips are smoothed over this many metres. A dip less deep than `SHALLOW` is a gap in the trees.
DIP, SHALLOW = 18.0, 1.5
# From this many metres down on, a sinkhole keeps moist soil and tall trees, and no house stands in it.
DEEP = (2.0, 4.0)


def plain(surface: np.ndarray) -> np.ndarray:
    """The even ground of the plain, from the grid of the whole surface."""
    step = 2 * place.HALF / surface.shape[0]
    cells = surface.shape[0] // JOINED
    blocks = surface[: cells * JOINED, : cells * JOINED].reshape(cells, JOINED, cells, JOINED)
    middle = np.median(blocks.transpose(0, 2, 1, 3).reshape(cells, cells, -1), axis=2)
    low = ndimage.percentile_filter(middle, LOWEST, size=max(3, int(WIDE / step / JOINED)), mode="nearest")
    return ndimage.gaussian_filter(low, SMOOTH / step / JOINED, mode="nearest")


def sample(grid: np.ndarray, x, y) -> np.ndarray:
    """The values of a grid over the whole ground at places."""
    step = 2 * place.HALF / grid.shape[0]
    return ndimage.map_coordinates(grid, [(place.HALF - np.asarray(y)) / step - 0.5, (np.asarray(x) + place.HALF) / step - 0.5], order=1, mode="nearest")


def bare(surface: ground.Ground) -> tuple[ground.Ground, np.ndarray]:
    """The ground without trees and ruins, and how much each cell of the whole is level land (1) or the floor of a sinkhole (0)."""
    even = plain(surface.all)
    grids, dips = [], []
    for grid, half in ((surface.all, place.HALF), (surface.inner, place.INNER)):
        step = 2 * half / grid.shape[0]
        level = sample(even, *ground.centres(half, grid.shape[0]))
        dip = np.maximum(level - ndimage.gaussian_filter(grid, DIP / step, mode="nearest") - SHALLOW, 0)
        dips.append(dip)
        grids.append(level - dip)
    return ground.Ground(*grids), 1 - np.clip((dips[0] - DEEP[0]) / (DEEP[1] - DEEP[0]), 0, 1)


def raised(levels: list[dict], heights: ground.Ground, zero: float) -> list[dict]:
    """The levels as tikal.relief wants them. `rise` is how far a terrace stands over the plain around it, which is not the same everywhere."""
    out = []
    for entry in levels:
        shape = place.area(entry["area"])
        edge = np.array(shape.buffer(25).exterior.segmentize(20).coords)
        out.append({**entry, "height": float(np.median(heights.at(edge[:, 0], edge[:, 1]))) + entry["rise"] - zero})
    return out
