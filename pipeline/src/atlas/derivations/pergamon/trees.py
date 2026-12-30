"""Trees around Pergamon: oaks on the hills, olives on the lower slopes, willows by the rivers, and the pines of today.

Nobody mapped the trees of the past, so they are laid out by chance: woods on the hills that were cut while the city was large and grew
back after it, and olives and vines on the slopes around it. Today's woods and orchards are the map's. The years are estimates.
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

GROUPS = 3000
# When the woods near the city were cut, and when some of them had grown back.
CUT, REGROWN = (-330, -120), (640, 860)
# Square metres for each tree of an orchard on the map.
ORCHARD = 150.0
# The plain lies below this height, where fields leave few trees.
PLAIN = 62.0
# The pines on the hill of the ruins were planted after the first digs.
PINES = (1890, 1965)


def plant(green: list, groves: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry, hill: BaseGeometry, streams: BaseGeometry, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=172)
    rng, now, first = trees.rng, place.NOW, place.here().first
    trees.parks(green, {"pine": 0.6, "round": 0.4})
    for shape in groves:
        x0, y0, x1, y1 = shape.bounds
        step = np.sqrt(ORCHARD) * (1 if np.hypot(*shape.centroid.coords[0]) < 5000 else 2)
        x, y = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)))
        start = int(rng.integers(1930, 1990))
        for a, b in zip(x[inside := shapely.contains_xy(shape, x, y)], y[inside], strict=True):
            trees.add(a + rng.normal(0, 0.6), b + rng.normal(0, 0.6), rng.uniform(3.2, 5.6), "olive", start, now)
    shapely.prepare(town)
    shapely.prepare(hill)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    rise = heights.at(spots[:, 0], spots[:, 1])
    for (x, y), z in zip(spots, rise, strict=True):
        if shapely.contains_xy(town, x, y) or z < PLAIN and rng.random() < 0.72:
            continue
        near = np.hypot(x, y) < 5500
        cut = int(rng.integers(*CUT)) if near or z < PLAIN or rng.random() < 0.35 else int(rng.integers(1500, 1940))
        spans = [(first, cut, "round" if z < 350 or rng.random() < 0.5 else "pine")]
        if rng.random() < 0.65:
            spans.append((int(rng.integers(*REGROWN)), int(rng.integers(1300, 1600)) if near else now, "round" if z < 350 else "pine"))
        if PLAIN < z < 220 and rng.random() < 0.5:
            spans += [(int(rng.integers(-420, -160)), int(rng.integers(560, 740)), "olive"), (int(rng.integers(1650, 1900)), now, "olive")]
        for dx, dy in rng.normal(0, 34, (int(rng.integers(5, 15 if near else 9)), 2)):
            for start, end, kind in spans:
                if end - start > 40:
                    trees.add(x + dx, y + dy, rng.uniform(4, 6) if kind == "olive" else rng.uniform(5, 10), kind, start, end)
    # Olives, almonds and oaks on the hill while nobody lived there, and the pines of today between the ruins.
    x0, y0, x1, y1 = hill.bounds
    for x, y in rng.uniform((x0, y0), (x1, y1), (1500, 2)):
        if not shapely.contains_xy(hill, x, y):
            continue
        throw = rng.random()
        if throw < 0.3:
            trees.add(x, y, rng.uniform(3, 6), "round" if throw < 0.18 else "olive", int(rng.integers(760, 900)), int(rng.integers(1150, 1230)))
        elif throw < 0.6:
            trees.add(x, y, rng.uniform(3, 6), "olive" if throw < 0.5 else "round", int(rng.integers(1420, 1700)), now if throw < 0.52 else 1895)
        elif throw < 0.76:
            trees.add(x, y, rng.uniform(6, 12), "pine", int(rng.integers(*PINES)), now)
    # Planes and willows along the rivers.
    for line in shapely.get_parts(streams.boundary):
        for at in np.arange(0, line.length, 60):
            if rng.random() < 0.45:
                p = line.interpolate(at)
                trees.add(p.x + rng.normal(0, 9), p.y + rng.normal(0, 9), rng.uniform(6, 13), "round", first, now)
    # Fruit trees by the houses.
    for b in standing:
        if b.kind in ("plastered", "whitewashed") and rng.random() < 0.25:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 17)
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(4, 9), "round" if rng.random() < 0.6 else "olive", max(b.start, 1880), now)
    return dry(trees.all(), waters)
