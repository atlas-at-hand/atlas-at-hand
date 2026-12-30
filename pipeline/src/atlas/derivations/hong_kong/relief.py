"""The bare ground of Hong Kong, estimated from a model of roofs and treetops.

Towers of a hundred metres stand on slopes that rise by a third, so the lowest cells around a place, which other cities take
(city/terrain.py), would cut the hills and leave the towers. Here only the ground away from today's buildings counts, and
the land under them is filled in from it and from the old shore. Land won from the sea is flat, about four metres up.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place

# The model's cells of 30 m see a building this far beyond its walls, in metres. A tower shows farther than a house.
BESIDE, TOWER = 14.0, 24.0
# Square metres of a building that counts, and metres of one that counts as a tower.
SMALL, HIGH = 120.0, 40.0
# Where more than this share of the ground around a place is under roofs or beside them, only parks and written heights count as known.
DENSE, AROUND = 0.3, 80.0
# Land won from the sea lies this high, and the old shore this high.
MADE, OLD_SHORE = 4.0, 2.0
# Woods on the hills are taken off, in metres.
CANOPY = 6.0
# The widths over which gaps are filled, in metres, the narrowest first.
WIDTHS = (25.0, 45.0, 80.0, 140.0, 260.0, 500.0)


def bare(surface: ground.Ground, sea: BaseGeometry, made: BaseGeometry, lakes: BaseGeometry, buildings: list[tuple[shapely.Polygon, float]], woods: list[shapely.Polygon],
         parks: list[shapely.Polygon],
         spots: list[tuple[shapely.Polygon, float]]) -> ground.Ground:
    """The ground under the houses. The sea lies at 0. `buildings` has today's outlines with their heights, and `spots` ground whose height is known."""
    built = [shape.buffer(TOWER if high > HIGH else BESIDE) for shape, high in buildings if shape.area > SMALL]
    grids = []
    for grid, half in ((surface.all, place.HALF), (surface.inner, place.INNER)):
        cells = grid.shape[0]
        step = 2 * half / cells
        window = shapely.box(-half, -half, half, half)

        def seen(shapes, cells: int = cells, step: float = step, half: float = half, window=window) -> np.ndarray:
            shapes = [s for s in shapes if not s.is_empty and s.intersects(window)]
            if not shapes:
                return np.zeros((cells, cells), bool)
            return rasterize(shapes, (cells, cells), transform=Affine(step, 0, -half, 0, -step, half), all_touched=False).astype(bool)

        water, won, under, still = seen([sea]), seen([made]), seen(built), seen([lakes])
        wooded = ndimage.gaussian_filter(seen(woods).astype(float), 30 / step)
        out = grid - CANOPY * wooded
        # Along the old shore the ground is known too.
        shore = ndimage.binary_dilation(won | water, iterations=max(1, round(12 / step))) & ~won & ~water
        known = ~under & ~water & ~won
        known &= (ndimage.gaussian_filter(under.astype(float), AROUND / step) < DENSE) | seen([p.buffer(-12) for p in parks])
        # A single tree or a flyover between towers stands above the ground around it.
        low = ndimage.percentile_filter(np.where(known, out, 1e4), 25, size=max(3, round(60 / step) // 2 * 2 + 1))
        known &= out < low + 12
        values = np.where(known, out, 0.0)
        near_shore = shore & under
        values[near_shore], known = OLD_SHORE, known | near_shore
        for shape, z in spots:
            inside = seen([shape])
            values[inside] = z
            known |= inside
        filled = _filled(values, known, [w / step for w in WIDTHS])
        # The ground is never above the roofs, and seams between the filled land and the known soften.
        filled = np.minimum(filled, np.maximum(grid, 1.0))
        soft = ndimage.gaussian_filter(filled, 14 / step)
        edge = ndimage.gaussian_filter((~known).astype(float), 14 / step)
        filled = filled * (1 - edge) + soft * edge
        flat = np.minimum(MADE, np.maximum(1.8, ndimage.gaussian_filter(np.where(won, MADE, OLD_SHORE), 20 / step)))
        filled = np.where(won, flat, np.maximum(filled, OLD_SHORE))
        filled = np.where(still, grid, filled)
        grids.append(np.where(water, 0.0, filled))
    return ground.Ground(*grids, surface.fine)


def _filled(values: np.ndarray, known: np.ndarray, sigmas: list[float]) -> np.ndarray:
    """The values with the gaps filled from what is known around them: from close by where enough is known there."""
    out, done = np.where(known, values, 0.0), known.astype(float)
    for sigma in sigmas:
        weight = ndimage.gaussian_filter(known.astype(float), sigma)
        near = ndimage.gaussian_filter(np.where(known, values, 0.0), sigma) / np.maximum(weight, 1e-9)
        share = np.clip(weight / 0.12, 0, 1) * (1 - done)
        out, done = out + near * share, done + share
    return out + near * (1 - done)


def spots(entries: list[dict], features: list) -> list[tuple[BaseGeometry, float]]:
    """Ground whose height is written by hand: streets that follow the slope, by their name on today's map, and places."""
    named: dict[str, list] = {}
    for f in features:
        if f.tags.get("highway") and f.shape.geom_type == "LineString" and not f.tags.get("tunnel") and not f.tags.get("bridge"):
            named.setdefault(f.tags.get("name:en") or f.tags.get("name", ""), []).append(f.shape)
    out = []
    for entry in entries:
        if "street" in entry:
            shape = shapely.union_all([place.plane(line) for line in named[entry["street"]]])
            if "near" in entry:
                shape = shape.intersection(shapely.Point(place.spot(entry["near"])).buffer(entry["within"]))
            if shape.is_empty:
                raise ValueError(f"{entry['street']} is not there")
        else:
            shape = shapely.Point(place.spot(entry["at"])).buffer(entry.get("radius", 20))
        out.append((shape.buffer(9), float(entry["z"])))
    return out
