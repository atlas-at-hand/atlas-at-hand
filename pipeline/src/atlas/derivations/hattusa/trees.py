"""Trees of Hattusa: oaks on the hills, the poplars and fruit trees of the villages, and today's woods.

Pollen from the lakes of central Anatolia shows open oak woods on the hills in the Bronze Age, which people cut for timber
and fuel. Nobody mapped them, so they are laid out by chance in groups on the hills away from the towns: thicker before
the city grew, thinner while it stood, growing back after it burned, and cut again for the fields of the villages, until
the woods of today are left. The years of each group are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.delhi.trees import dry

# Groups of oaks over the ground, and the years in which the woods were cut and grew back.
GROUPS = 1700
CUT, REGROWN = (-1650, -1500), (-1100, -800)


def plant(green: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1180)
    rng = trees.rng
    trees.parks(green, {"round": 0.85, "pine": 0.15})
    shapely.prepare(town)
    for x, y in rng.uniform(-place.HALF, place.HALF, (GROUPS, 2)):
        if shapely.contains_xy(town, x, y):
            continue
        near = np.hypot(x, y) < 6000
        # Most groups were cut while the city stood, and many of those grew back after it fell, until the villages' fields.
        first = place.here().first if rng.random() < 0.7 else int(rng.integers(*REGROWN))
        cut = int(rng.integers(*CUT)) if rng.random() < 0.75 else int(rng.integers(1700, 1960))
        spans = [(first, cut)] if first < CUT[0] else []
        if rng.random() < 0.55:
            spans.append((int(rng.integers(*REGROWN)), int(rng.integers(1500, 1960))))
        for dx, dy in rng.normal(0, 30, (int(rng.integers(4, 12 if near else 8)), 2)):
            for start, end in spans:
                if end - start > 40:
                    trees.add(x + dx, y + dy, rng.uniform(5, 10), "round", start, end)
    # Poplars, walnuts and fruit trees by the village houses.
    for b in standing:
        if b.kind in ("plastered", "mudbrick") and rng.random() < 0.35:
            cx, cy = b.shape.centroid.coords[0]
            for _ in range(int(rng.integers(1, 4))):
                a, r = rng.uniform(0, 2 * np.pi), rng.uniform(7, 16)
                tall = rng.random() < 0.4
                trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(12, 20) if tall else rng.uniform(5, 9), "cypress" if tall else "round",
                          max(b.start, 1900), place.NOW)
    return dry(trees.all(), waters)
