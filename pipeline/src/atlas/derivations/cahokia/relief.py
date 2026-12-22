"""The ground of Cahokia without what the map draws as landmarks.

The USGS's bare earth holds the mounds as they lie today, worn and spread, and the landfills of the last decades. The
map draws both as landmarks with their years, so the ground under them is filled in from its edge. Pits of quarries that
lie below the river are filled to its level.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.interpolate import griddata
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place

# No ground lies below this, in metres: about the lowest water of the Mississippi here.
LOWEST = 116.0


def without(heights: ground.Ground, shapes: list[BaseGeometry]) -> ground.Ground:
    """The same ground with each of `shapes` filled in from the heights around it."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        out, step = np.maximum(grid, LOWEST), 2 * half / grid.shape[0]
        for shape in shapes:
            west, south, east, north = shape.buffer(3 * step).bounds
            rows = slice(max(0, int((half - north) / step)), max(0, int((half - south) / step) + 1))
            columns = slice(max(0, int((west + half) / step)), max(0, int((east + half) / step) + 1))
            part = out[rows, columns]
            if part.size < 9:
                continue
            y, x = np.mgrid[rows.start:rows.start + part.shape[0], columns.start:columns.start + part.shape[1]]
            x, y = (x + 0.5) * step - half, half - (y + 0.5) * step
            hidden = shapely.contains_xy(shape, x, y)
            beside = shapely.contains_xy(shape.buffer(2.5 * step), x, y) & ~hidden
            if not hidden.any() or beside.sum() < 4:
                continue
            known = np.column_stack([x[beside], y[beside]])
            there = np.column_stack([x[hidden], y[hidden]])
            filled = griddata(known, part[beside], there, method="linear")
            gaps = np.isnan(filled)
            if gaps.any():
                filled[gaps] = griddata(known, part[beside], there[gaps], method="nearest")
            part[hidden] = filled
        grids.append(out)
    return ground.Ground(*grids)
