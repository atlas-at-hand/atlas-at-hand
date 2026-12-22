"""Trees of the plain and the hills of Ephesus: oaks and pines, the olives and orchards of every age, and today's woods.

Nobody mapped the trees of the past, so they are laid out by chance: oaks thick in the valleys when the first farmers came, as the
excavators of Çukuriçi Höyük found, thinner while the city was large. Olives grow on the slopes from the Greeks on, and
today's woods and orchards are the map's. The years of each group are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.delhi.trees import dry
from atlas.derivations.troy.trees import orchards

__all__ = ["orchards", "plant"]

GROUPS = 2600
# When the woods near the city were cut, and when some of them had grown back.
CUT, REGROWN = (-900, -150), (650, 900)
# Square metres for each tree of an orchard on the map.
ORCHARD = 150.0


def plant(green: list, groves: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry, streams: BaseGeometry, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=356)
    rng = trees.rng
    trees.parks(green, {"pine": 0.75, "round": 0.25})
    now, first = place.NOW, place.here().first
    for shape in groves:
        x0, y0, x1, y1 = shape.bounds
        step = np.sqrt(ORCHARD) * (1 if np.hypot(*shape.centroid.coords[0]) < 5000 else 2)
        x, y = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)))
        start = int(rng.integers(1935, 1995))
        # Tangerines and peaches on the plain, olives on the slopes.
        kind = "round" if heights.at(np.array([(x0 + x1) / 2]), np.array([(y0 + y1) / 2]))[0] < 22 else "olive"
        for a, b in zip(x[inside := shapely.contains_xy(shape, x, y)], y[inside], strict=True):
            trees.add(a + rng.normal(0, 0.6), b + rng.normal(0, 0.6), rng.uniform(3.2, 5.6), kind, start, now)
    shapely.prepare(town)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    rise = heights.at(spots[:, 0], spots[:, 1])
    for (x, y), z in zip(spots, rise, strict=True):
        if z < 11 or shapely.contains_xy(town, x, y):
            continue
        near = np.hypot(x, y) < 5000
        cut = int(rng.integers(*CUT)) if near or rng.random() < 0.4 else int(rng.integers(1500, 1950))
        spans = [(first, cut, "round" if rng.random() < 0.7 else "pine")]
        if rng.random() < 0.6:
            spans.append((int(rng.integers(*REGROWN)), int(rng.integers(1250, 1500)) if near else int(rng.integers(1700, 1960)), "round"))
        if z < 160 and rng.random() < 0.45:
            spans += [(int(rng.integers(-700, -200)), int(rng.integers(560, 800)), "olive"), (int(rng.integers(1650, 1880)), now, "olive")]
        for dx, dy in rng.normal(0, 32, (int(rng.integers(5, 15 if near else 9)), 2)):
            for start, end, kind in spans:
                if end - start > 40:
                    trees.add(x + dx, y + dy, rng.uniform(4, 6) if kind == "olive" else rng.uniform(6, 11), kind, start, end)
    # Willows and poplars along the streams.
    for line in shapely.get_parts(streams.boundary):
        for at in np.arange(0, line.length, 60):
            if rng.random() < 0.5:
                p = line.interpolate(at)
                trees.add(p.x + rng.normal(0, 9), p.y + rng.normal(0, 9), rng.uniform(6, 13), "round", first, now)
    # Fruit trees and vines by the houses.
    for b in standing:
        if b.kind in ("plastered", "whitewashed") and rng.random() < 0.3:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 17)
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(4, 9), "round" if rng.random() < 0.6 else "olive", max(b.start, 1880), now)
    return dry(trees.all(), waters)
