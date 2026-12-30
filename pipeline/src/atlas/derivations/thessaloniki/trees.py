"""Trees around the Thermaic Gulf: the oaks of the hills, poplars and willows by the rivers, today's woods and the pines that
were planted above the city.

Nobody mapped the old ones, so they are laid out by chance: thick on the hills before the city, thinner as it cut them for
wood, few by the end of the Ottoman age. The pine wood of Seih Sou was planted from 1929 on and half of it burned in 1997.
Today's woods and orchards are the map's. The years of each group are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.corinth.trees import grown
from atlas.derivations.delhi.trees import dry

GROUPS = 3000
# Square metres for each tree of an orchard on the map near the city, and farther out.
ORCHARD = (140.0, 460.0)
# Above this height oaks grew in woods, and below it lay fields once there was a city.
HILLS = 110.0


def plant(green: list, groves: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry, geography: dict, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=26)
    rng = trees.rng
    trees.parks(green, {"round": 0.55, "pine": 0.45})
    grown(geography, trees)
    now, first = place.NOW, place.here().first
    for shape in groves:
        x0, y0, x1, y1 = shape.bounds
        step = np.sqrt(ORCHARD[0] if np.hypot(*shape.centroid.coords[0]) < 5500 else ORCHARD[1])
        x, y = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)))
        start = int(rng.integers(1900, 1985))
        inside = shapely.contains_xy(shape, x, y)
        for a, b in zip(x[inside], y[inside], strict=True):
            trees.add(a + rng.normal(0, 0.6), b + rng.normal(0, 0.6), rng.uniform(3.5, 6), "olive" if rng.random() < 0.5 else "round", start, now)
    shapely.prepare(town)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    for (x, y), z in zip(spots, heights.at(spots[:, 0], spots[:, 1]), strict=True):
        if z < 1 or shapely.contains_xy(town, x, y):
            continue
        near = np.hypot(x, y) < 7000
        if z > HILLS:
            # Woods of oak, cut a little by every age and nearly gone near the city by the end of the Ottoman age.
            spans = [(first, int(rng.integers(-250, 700)) if rng.random() < 0.35 else int(rng.integers(1450, 1850)) if near else now)]
        else:
            spans = [(first, int(rng.integers(-600, 100)))]
            if rng.random() < 0.45:
                spans.append((int(rng.integers(600, 1500)), int(rng.integers(1850, 1960)) if near else now))
        size = (4, 13) if z > HILLS else (3, 8)
        for dx, dy in rng.normal(0, 38, (int(rng.integers(*size)), 2)):
            for start, end in spans:
                if end - start > 40:
                    trees.add(x + dx, y + dy, rng.uniform(6, 13), "round", start, end)
    # Trees by the low houses of the suburbs and the upper town.
    for b in standing:
        if b.kind in ("plastered", "villa") and rng.random() < 0.22:
            cx, cy = b.shape.centroid.coords[0]
            for _ in range(int(rng.integers(1, 3))):
                a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 17)
                trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(3.5, 9), "round" if rng.random() < 0.8 else "cypress", max(b.start, 1900), now)
    return dry(trees.all(), waters)
