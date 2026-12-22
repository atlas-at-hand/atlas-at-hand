"""Trees of the plain and the hills of Troy: oaks, the olives and orchards of every age, and today's woods.

Valonia oaks stood in open groups on the hills, and willows and tamarisks along the rivers. Nobody mapped them, so they are laid
out by chance: thicker before the towns grew, thinner while Troy VI and the Greek and Roman city stood. Olives grow on the
slopes from the Greeks on, and today's woods and orchards are the map's. The years of each group are estimates.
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

GROUPS = 2600
# When the oaks near the city were cut, and when some of them had grown back.
CUT, REGROWN = (-1700, -1200), (-1050, -750)
# Square metres for each tree of an orchard on the map.
ORCHARD = 130.0


def orchards(features: list[Feature]) -> list[shapely.Polygon]:
    shapes = [place.plane(f.shape) for f in features if f.tags.get("landuse") == "orchard" and f.shape.geom_type.endswith("Polygon")]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return [p for s in shapes for p in place.polygons(shapely.make_valid(s).intersection(window))]


def plant(green: list, groves: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry, streams: BaseGeometry, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1184)
    rng = trees.rng
    trees.parks(green, {"pine": 0.6, "round": 0.4})
    now, first = place.NOW, place.here().first
    for shape in groves:
        x0, y0, x1, y1 = shape.bounds
        step = np.sqrt(ORCHARD) * (1 if np.hypot(*shape.centroid.coords[0]) < 6000 else 1.7)
        x, y = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)))
        start = int(rng.integers(1930, 1995))
        for a, b in zip(x[inside := shapely.contains_xy(shape, x, y)], y[inside], strict=True):
            trees.add(a + rng.normal(0, 0.6), b + rng.normal(0, 0.6), rng.uniform(3.5, 6), "olive", start, now)
    shapely.prepare(town)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    rise = heights.at(spots[:, 0], spots[:, 1])
    for (x, y), z in zip(spots, rise, strict=True):
        if z < 11 or shapely.contains_xy(town, x, y):
            continue
        near = np.hypot(x, y) < 6000
        olives = z < 90 and rng.random() < 0.35
        cut = int(rng.integers(*CUT)) if near or rng.random() < 0.5 else int(rng.integers(1500, 1950))
        spans = [(first, cut, "round")]
        if rng.random() < 0.6:
            spans.append((int(rng.integers(*REGROWN)), int(rng.integers(-500, 0)) if near else int(rng.integers(1700, 1960)), "round"))
        if olives:
            spans += [(int(rng.integers(-600, -200)), int(rng.integers(500, 800)), "olive"), (int(rng.integers(1650, 1850)), now, "olive")]
        elif rng.random() < 0.6:
            spans.append((int(rng.integers(600, 900)), int(rng.integers(1750, 1950)), "round"))
        for dx, dy in rng.normal(0, 32, (int(rng.integers(4, 13 if near else 8)), 2)):
            for start, end, kind in spans:
                if end - start > 40:
                    trees.add(x + dx, y + dy, rng.uniform(4, 6) if kind == "olive" else rng.uniform(6, 11), kind, start, end)
    # Willows and poplars along the streams.
    for line in shapely.get_parts(streams.boundary):
        for at in np.arange(0, line.length, 42):
            if rng.random() < 0.6:
                p = line.interpolate(at)
                trees.add(p.x + rng.normal(0, 9), p.y + rng.normal(0, 9), rng.uniform(6, 13), "round", first, now)
    # Fruit trees by the village houses.
    for b in standing:
        if b.kind in ("plastered", "whitewashed") and rng.random() < 0.4:
            cx, cy = b.shape.centroid.coords[0]
            for _ in range(int(rng.integers(1, 4))):
                a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 17)
                trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(4, 9), "round" if rng.random() < 0.6 else "olive", max(b.start, 1880), now)
    return dry(trees.all(), waters)
