"""Trees between the two gulfs: the pines and oaks of the hills, the olives of every age, and today's woods and groves.

Nobody mapped the old ones, so they are laid out by chance: Aleppo pines and oaks on the slopes, thinner while the ancient city
stood, and olives in the plain and on the terraces from the Greeks on. Today's woods and orchards are the map's. The years of
each group are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.delhi.trees import dry
from atlas.importers.osm import Feature

GROUPS = 3400
# Square metres for each tree of an orchard on the map near the city, and farther out.
ORCHARD = (130.0, 420.0)
# Above this height the slopes have pines and firs and no olives.
OLIVES = 260.0


def orchards(features: list[Feature]) -> list[shapely.Polygon]:
    shapes = [place.plane(f.shape) for f in features if f.tags.get("landuse") == "orchard" and f.shape.geom_type.endswith("Polygon")]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return [p for s in shapes for p in place.polygons(shapely.make_valid(s).intersection(window))]


def grown(geography: dict, trees: Planting) -> None:
    """The groves of the ancient city, drawn by hand."""
    for grove in geography["groves"]:
        area = place.area(grove["area"])
        x0, y0, x1, y1 = area.bounds
        spots = trees.rng.uniform((x0, y0), (x1, y1), (grove["count"] * 3, 2))
        inside = spots[shapely.contains_xy(area, spots[:, 0], spots[:, 1])][:grove["count"]]
        for x, y in inside:
            trees.add(x, y, trees.rng.uniform(8, 15), grove["kind"], place.year(grove["from"]), place.year(grove["to"]))


def plant(green: list, groves: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry, geography: dict, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=734)
    rng = trees.rng
    trees.parks(green, {"pine": 0.75, "round": 0.25})
    grown(geography, trees)
    now, first = place.NOW, place.here().first
    for shape in groves:
        x0, y0, x1, y1 = shape.bounds
        step = np.sqrt(ORCHARD[0] if np.hypot(*shape.centroid.coords[0]) < 5500 else ORCHARD[1])
        x, y = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)))
        start = int(rng.integers(1880, 1985))
        inside = shapely.contains_xy(shape, x, y)
        for a, b in zip(x[inside], y[inside], strict=True):
            trees.add(a + rng.normal(0, 0.6), b + rng.normal(0, 0.6), rng.uniform(3.5, 6), "olive", start, now)
    shapely.prepare(town)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    for (x, y), z in zip(spots, heights.at(spots[:, 0], spots[:, 1]), strict=True):
        if z < 3 or shapely.contains_xy(town, x, y):
            continue
        near = np.hypot(x, y) < 6000
        kind = "pine" if rng.random() < (0.8 if z > OLIVES else 0.45) else "round"
        # The city's fields and its need of wood thinned the trees near it; on the mountains they stayed.
        cut = int(rng.integers(-1200, -500)) if z < OLIVES else int(rng.integers(1500, 1950))
        spans = [(first, cut, kind)]
        if z < OLIVES and rng.random() < 0.75:
            spans += [(int(rng.integers(-700, -350)), int(rng.integers(300, 750)), "olive"), (int(rng.integers(950, 1250)), int(rng.integers(1700, 1826)), "olive"),
                      (int(rng.integers(1835, 1900)), now if not near else int(rng.integers(1970, 2010)), "olive")]
        elif rng.random() < 0.6:
            spans.append((int(rng.integers(600, 900)), now if z > OLIVES else int(rng.integers(1750, 1950)), kind))
        for dx, dy in rng.normal(0, 34, (int(rng.integers(4, 13 if near else 9)), 2)):
            for start, end, sort in spans:
                if end - start > 40:
                    trees.add(x + dx, y + dy, rng.uniform(4, 6) if sort == "olive" else rng.uniform(6, 13), sort, start, end)
    # Orange, lemon and olive trees by the houses outside the middle of the towns.
    for b in standing:
        if b.kind in ("plastered", "whitewashed") and rng.random() < 0.3:
            cx, cy = b.shape.centroid.coords[0]
            for _ in range(int(rng.integers(1, 4))):
                a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 17)
                trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(3.5, 8), "round" if rng.random() < 0.6 else "olive", max(b.start, 1880), now)
    return dry(trees.all(), waters)
