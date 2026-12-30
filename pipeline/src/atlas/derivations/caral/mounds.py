"""The ground under the buildings of Caral. The model of heights holds their mounds as hills, which landmarks draw, so they are taken
out of it. The floors of the round plazas lie below the ground, so a hole is dug for each."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, place

# How far a mound reaches beyond the walls that OpenStreetMap outlines, in metres.
FOOT = 9.0
# How far below its floor the ground lies under a plaza, so that the floor covers it.
UNDER = 0.35


def without(surface: ground.Ground, mounds: list[BaseGeometry]) -> ground.Ground:
    """The ground as it lies around the mounds, and under them as a slope between."""
    return relief(surface, surface, shapely.Polygon(), shapely.union_all([m.buffer(FOOT) for m in mounds]))


def plazas(marks: list[dict]) -> list[tuple[float, float, float, float, float]]:
    """The middle of each sunken plaza, the radius of its floor and of its ring, and the height of its floor above the sea."""
    out = []
    for mark in marks:
        shape = next((s for s in (mark["shape"], *(p.get("shape", {}) for p in mark["phases"])) if s.get("plaza")), None)
        if shape is None:
            continue
        right, ahead, outer, inner, deep, _ = shape["plaza"]
        (x, y, z), a = mark["at"], np.radians(mark["turn"])
        out.append((x + np.cos(a) * right + np.sin(a) * ahead, y - np.sin(a) * right + np.cos(a) * ahead, inner / 2, outer / 2, z - deep))
    return out


def dug(heights: ground.Ground, marks: list[dict]) -> ground.Ground:
    """The finer ground with a hole under each plaza. Its edge lies under the ring of masonry around it."""
    grid = heights.inner.copy()
    x, y = ground.centres(place.INNER, grid.shape[0], heights.fine)
    for px, py, inner, outer, floor in plazas(marks):
        inside = np.hypot(x - px, y - py) < (inner + outer) / 2
        grid[inside] = np.minimum(grid[inside], floor - UNDER)
    return ground.Ground(heights.all, grid, heights.fine)
