"""The Moskva, the Yauza and the Neglinnaya in every age, and the level of their water.

Today's rivers and ponds are OpenStreetMap's. Before 1786 the drainage canal south of the Kremlin was not there, and
before 1819 the Neglinnaya ran open past the Kremlin, dammed into ponds, with a moat beside Red Square. Their courses
are drawn by hand in content/moscow/geography.yaml, and so are the waters dug later, such as the rowing canal.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Ponds smaller than this, in square metres, are pools and basins of plants, and are left to the map's green land.
SMALLEST = 3000
RIVERS = {"river", "canal", "oxbow", "stream_pool"}


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The rivers and canals, and all water of today that is large enough to read as water."""
    rivers = [shapely.make_valid(place.plane(f.shape)) for f in features
              if f.shape.geom_type.endswith("Polygon") and (f.tags.get("water") in RIVERS or f.tags.get("waterway") == "riverbank")]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    river = shapely.union_all(rivers).intersection(window).buffer(2).buffer(-2)
    return river, shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)])


def dug(geography: dict, features: list[Feature]) -> list[tuple[int, BaseGeometry]]:
    """Waters of today that were dug or dammed later, each with the year it was first filled."""
    shapes = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon")}
    out = []
    for entry in geography["dug"]:
        parts = [shapes[name] for name in entry.get("osm", [])] + ([place.area(entry["area"])] if "area" in entry else [])
        # A canal that the map has only as a line in the river's area, as wide as it is.
        parts += [place.plane(f.shape).buffer(entry["width"] / 2) for f in features if f.id in entry.get("lines", []) and f.shape.geom_type == "LineString"]
        if missing := set(entry.get("osm", [])) - shapes.keys():
            raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
        out.append((place.year(entry["from"]), shapely.union_all(parts).buffer(3)))
    return out


def waters(geography: dict, whole: BaseGeometry, later: list[tuple[int, BaseGeometry]]) -> Waters:
    """Today's water, and all water until each year of the geography."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    courses = {name: course(points) for name, points in geography["rivers"]["channels"].items()}
    ponds = {name: place.area(points).buffer(-8).buffer(8) for name, points in geography["rivers"]["ponds"].items()}
    ages = []
    for age in geography["rivers"]["ages"]:
        until = place.year(age["until"])
        if until == place.NOW:
            ages.append((until, whole))
            continue
        gone = shapely.union_all([shape for year, shape in later if year > until])
        shape = shapely.union_all([whole.difference(gone), *(courses[n] for n in age.get("channels", [])), *(ponds[n] for n in age.get("ponds", []))])
        ages.append((until, shape.intersection(window).buffer(2).buffer(-2)))
    return Waters(whole, ages)


def course(points: list[list[float]], step: float = 15) -> BaseGeometry:
    """A stream of which every point has its own width, smoothed less than a river's so that it keeps its bends by the walls."""
    spots = [(place.spot(p[:2]), p[2] / 2) for p in points]
    line = shapely.LineString([s for s, _ in spots])
    at = [line.project(shapely.Point(s)) for s, _ in spots]
    reach = np.arange(0, line.length + step, step)
    x, y, wide = (np.interp(reach, at, values) for values in ([s[0] for s, _ in spots], [s[1] for s, _ in spots], [w for _, w in spots]))
    kernel = np.ones(5) / 5
    x, y, wide = (np.convolve(np.pad(v, 2, mode="edge"), kernel, mode="valid") for v in (x, y, wide))
    return shapely.LineString(np.column_stack([x, y])).buffer(1, quad_segs=4).union(
        shapely.union_all([shapely.Point(a, b).buffer(w, 8) for a, b, w in zip(x, y, wide, strict=True)])).buffer(3).buffer(-3)


def level(surface: ground.Ground, bare: ground.Ground, water: BaseGeometry) -> ground.Ground:
    """The bare ground with the water at its own level.

    The model of heights holds the water as it lies between dams, and a narrow river's banks spill into its cells. The
    level of each place is the lowest height of the water around it, smoothed, so that it falls in steps at the dams.
    """
    grids = []
    for raw, grid, half in ((surface.all, bare.all, place.HALF), (surface.inner, bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(water, x.ravel(), y.ravel()).reshape(x.shape)
        out = grid.copy()
        if wet.any():
            step = 2 * half / grid.shape[0]
            # The lowest water within 300 metres, then spread over the dry land so that every wet cell finds one.
            size = max(3, int(300 / step) | 1)
            low = ndimage.minimum_filter(np.where(wet, raw, np.inf), size=size)
            known = np.isfinite(low)
            _, (rows, columns) = ndimage.distance_transform_edt(~known, return_indices=True)
            low = low[rows, columns]
            low = ndimage.gaussian_filter(low, sigma=max(1.0, 150 / step))
            out[wet] = low[wet] - 0.5
            # No bank lies below its water.
            near = ndimage.binary_dilation(wet, iterations=2) & ~wet
            out[near] = np.maximum(out[near], low[near] + 0.6)
        grids.append(out)
    return ground.Ground(*grids)


class Dry:
    """Tells from when on a place is land."""

    def __init__(self, waters: Waters):
        self.ages = [(until, shape) for until, shape in waters.ages if until != place.NOW]
        for _, shape in self.ages:
            shapely.prepare(shape)

    def since(self, at: shapely.Point) -> int | None:
        return max((until for until, shape in self.ages if shape.contains(at)), default=None)
