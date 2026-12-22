"""The sea at Troy in every age: the bay that the Karamenderes and the Dümrek filled with silt.

content/troy/geography.yaml says for each age where the rivers' flats ended, as a line from the western ridge to the eastern
hills. North of it, ground that is low today was water, so that the hills give the bay its shores. The ground is today's,
since nobody can say how deep the silt lies everywhere, so the old bay lies on the level of today's plain, which rises by
nine metres over eight kilometres, and not at the sea's.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller water of today is a pool, not a lake.
SMALLEST = 3000
# The size of the squares, in metres, in which the ground is looked at to find the low land.
SQUARE = 25.0
# Dykes and roads on the plain are smoothed away over this many metres, so that the old bay lies level.
SMOOTH = 70.0


def beds(features: list[Feature], widths: dict[str, float]) -> dict[str, BaseGeometry]:
    """The streams, which the map has only as lines, as wide as the geography says."""
    lines: dict[str, list] = {}
    for f in features:
        if f.id in widths and f.shape.geom_type.endswith("LineString"):
            lines.setdefault(f.id, []).append(place.plane(f.shape))
    if missing := set(widths) - set(lines):
        raise ValueError(f"no stream {', '.join(sorted(missing))} in the map")
    return {name: shapely.union_all(shapes).buffer(widths[name] / 2) for name, shapes in lines.items()}


def low(heights: ground.Ground, area: BaseGeometry, below: float) -> BaseGeometry:
    """The ground inside an area that lies below a height, with smooth edges."""
    x0, y0, x1, y1 = area.bounds
    xs, ys = np.arange(x0, x1, SQUARE) + SQUARE / 2, np.arange(y0, y1, SQUARE) + SQUARE / 2
    x, y = np.meshgrid(xs, ys)
    z = ndimage.gaussian_filter(heights.at(x.ravel(), y.ravel()).reshape(x.shape), 1.2)
    wet = (z < below) & shapely.contains_xy(area, x.ravel(), y.ravel()).reshape(x.shape)
    rows = []
    for row, at in zip(wet, ys, strict=True):
        edges = np.flatnonzero(np.diff(np.concatenate([[False], row, [False]]).astype(int)))
        rows += [shapely.box(x0 + a * SQUARE, at - SQUARE / 2, x0 + b * SQUARE, at + SQUARE / 2) for a, b in zip(edges[::2], edges[1::2], strict=True)]
    return shapely.union_all(rows).buffer(30).buffer(-60).buffer(30).simplify(6)


def bay(geography: dict, heights: ground.Ground) -> list[tuple[int, BaseGeometry]]:
    """The bay until each year of the geography, largest first."""
    ridge = place.area(geography["ridge"]).union(rough(place.area(geography["tongue"]), 25, 400))
    top = place.HALF * 0.65
    out = []
    for age in geography["bay"]:
        front = [place.spot(p) for p in age["front"]]
        north = shapely.Polygon([*front, (front[-1][0], front[-1][1] + 300), (3600, 5000), (3600, top), (front[0][0], top)])
        shape = low(heights, rough(shapely.make_valid(north), 60, 900).difference(ridge), age["below"])
        out.append((place.year(age["until"]), shape))
    return out


def ages(geography: dict, sea: BaseGeometry, lakes: BaseGeometry, streams: dict[str, BaseGeometry], heights: ground.Ground) -> Waters:
    """Today's water, and the whole water until each year in which the shore is drawn anew."""
    besik, dug = geography["besik"], {name: place.year(y) for name, y in geography["rivers_from"].items()}
    inlet, inlet_until = low(heights, place.area(besik["area"]), besik["below"]), place.year(besik["until"])
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    bays = bay(geography, heights)
    found = []
    for until in sorted({u for u, _ in bays} | {inlet_until}):
        parts = [sea, next(shape for u, shape in bays if until <= u), *(shape for name, shape in streams.items() if dug.get(name, -9999) < until)]
        if until <= inlet_until:
            parts.append(inlet)
        found.append((until, _whole(parts).intersection(window)))
    return Waters(_whole([sea, lakes, *streams.values()]).intersection(window), found)


def _whole(parts: list[BaseGeometry]) -> BaseGeometry:
    """The parts as one, without specks of land in the water or puddles on the land."""
    joined = shapely.union_all(parts).buffer(4).buffer(-4)
    out = []
    for p in place.polygons(joined):
        if p.area > SMALLEST:
            out.append(shapely.Polygon(p.exterior, [hole for hole in p.interiors if shapely.Polygon(hole).area > SMALLEST]))
    return shapely.union_all(out)


def levelled(heights: ground.Ground, wet: BaseGeometry) -> ground.Ground:
    """The same ground without dykes and banks where the bay once lay."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        step = 2 * half / grid.shape[0]
        x, y = ground.centres(half, grid.shape[0])
        inside = shapely.contains_xy(wet, x.ravel(), y.ravel()).reshape(x.shape).astype(float)
        weight = ndimage.gaussian_filter(inside, SMOOTH / step)
        mean = ndimage.gaussian_filter(grid * inside, SMOOTH / step) / np.maximum(weight, 1e-3)
        share = np.clip(ndimage.gaussian_filter(inside, 25 / step) * 2 - 1, 0, 1)
        grids.append(grid * (1 - share) + mean * share)
    return ground.Ground(*grids)
