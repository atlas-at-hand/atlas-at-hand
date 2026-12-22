"""Trees of the plain of Argos: oaks and pines on the hills, olives of every age, and today's orange groves.

Nobody mapped the trees of the past, so they are laid out by chance: thicker before the towns grew, thinner while Mycenae and
later Argos cut them. Olives grow on the lower slopes from the Bronze Age on. Today's groves are the map's. Oranges came to fill
the plain in the 20th century, so each grove takes a year between 1920 and 1985 by chance.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.delhi.trees import dry

GROUPS = 9000
CUT, REGROWN = (-1700, -1250), (-1100, -800)
# Metres between the trees of a grove near one of the towns and sites, and elsewhere. Real ones stand about 5 metres apart.
NEAR, FAR = 17.0, 34.0
SITES = ((-300, 8900), (1330, 4690), (-3100, -1800), (3560, -5700), (3500, -9300), (-3690, -10_900))


def plant(green: list, groves: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1184)
    rng = trees.rng
    trees.parks([(s, d * 2.5) for s, d in green], {"pine": 0.45, "round": 0.3, "olive": 0.15, "cypress": 0.1})
    now, first = place.NOW, place.here().first
    for shape in groves:
        x0, y0, x1, y1 = shape.bounds
        at = shape.centroid
        step = NEAR if min(np.hypot(at.x - a, at.y - b) for a, b in SITES) < 1500 else FAR
        x, y = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)))
        turn = np.radians(rng.uniform(0, 90))
        u, v = at.x + (x - at.x) * np.cos(turn) - (y - at.y) * np.sin(turn), at.y + (x - at.x) * np.sin(turn) + (y - at.y) * np.cos(turn)
        # Olives stay on the slopes, oranges need the water of the plain.
        orange = float(heights.at(at.x, at.y)[0]) < 60
        start = int(rng.integers(1920, 1985)) if orange else int(rng.integers(1750, 1950))
        inside = shapely.contains_xy(shape, u, v)
        for a, b in zip(u[inside], v[inside], strict=True):
            trees.add(a + rng.normal(0, 0.8), b + rng.normal(0, 0.8), rng.uniform(3, 4.6) if orange else rng.uniform(4, 6.5), "round" if orange else "olive", start, now)
    shapely.prepare(town)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    for (x, y), z in zip(spots, heights.at(spots[:, 0], spots[:, 1]), strict=True):
        if z < 3 or shapely.contains_xy(town, x, y):
            continue
        near = min(np.hypot(x - a, y - b) for a, b in SITES) < 3500
        olives = 12 < z < 220 and rng.random() < 0.5
        kind = "pine" if z > 150 and rng.random() < 0.4 else "round"
        cut = int(rng.integers(*CUT)) if near or rng.random() < 0.5 else int(rng.integers(1500, 1900))
        spans = [(first, cut, kind)]
        if rng.random() < 0.5:
            spans.append((int(rng.integers(*REGROWN)), int(rng.integers(-600, -200)) if near else int(rng.integers(1700, 1900)), kind))
        if olives:
            spans += [(int(rng.integers(-1600, -1300)), int(rng.integers(-1180, -1100)), "olive"), (int(rng.integers(-700, -300)), int(rng.integers(450, 800)), "olive"),
                      (int(rng.integers(1200, 1800)), now, "olive")]
        elif rng.random() < 0.5:
            spans.append((int(rng.integers(600, 900)), int(rng.integers(1750, 1950)), kind))
        for dx, dy in rng.normal(0, 42, (int(rng.integers(4, 12 if near else 8)), 2)):
            for start, end, name in spans:
                if end - start > 40:
                    trees.add(x + dx, y + dy, rng.uniform(4, 6.5) if name == "olive" else rng.uniform(5, 12), name, start, end)
    # Fruit trees by the houses of the villages.
    for b in standing:
        if b.kind in ("plastered", "villa", "house") and rng.random() < 0.3:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 17)
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(3, 7), "round" if rng.random() < 0.7 else "cypress", max(b.start, 1880), now)
    return dry(trees.all(), waters)
