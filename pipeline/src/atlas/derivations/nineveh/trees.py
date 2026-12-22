"""Trees of Nineveh and Mosul: willows, poplars and tamarisks along the rivers, the orchards and gardens of each age, trees in some
courts, and today's parks and forest.

Where each tree stood is drawn by chance, thickest near the water of its age. The plain itself was open grain land.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.trees import _dry
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.trees import Planting, scatter

# Orchards of figs, pomegranates, almonds and vines, with poplars, cypresses and a few date palms.
ORCHARD = {"round": 0.72, "olive": 0.12, "cypress": 0.12, "palm": 0.04}
# Trees by the water: poplars are drawn as cypresses.
BANK = {"round": 0.7, "cypress": 0.3}
# Groups of trees, and how far from the river, in metres, they grow thin.
GROUPS, FAR = 3000, 1100


def plant(green: list, geography: dict, valley: BaseGeometry, waters: Waters, buildings: list[Building]) -> np.ndarray:
    # A tree stands on land in its own years: _dry looks at the water of each age, so nothing is closed here for all of them.
    trees = Planting(shapely.Polygon(), buildings, seed=705)
    rng = trees.rng
    trees.parks(green, {"round": 0.6, "pine": 0.25, "palm": 0.15})
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(ORCHARD), p=list(ORCHARD.values()))
            trees.add(x, y, rng.uniform(6, 13), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    old, now = waters.ages[0][1], waters.today
    moved, first = place.year(geography["river"]["old"]["until"]), place.here().first
    shapely.prepare([valley, old, now])
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))):
        at, ancient = shapely.Point(x, y), i % 2 == 0
        river = old if ancient else now
        if rng.random() < min(0.97 if valley.contains(at) else 0.995, river.distance(at) / FAR):
            continue
        if ancient:
            start, end = int(rng.integers(first, -1500)) if rng.random() < 0.5 else first, int(rng.integers(-400, moved))
        else:
            start, end = int(rng.integers(moved, 1700)), int(rng.integers(1930, 2400))
        for dx, dy in rng.normal(0, 38, (int(rng.integers(6, 16)), 2)):
            trees.add(x + dx, y + dy, rng.uniform(5, 12), rng.choice(list(BANK), p=list(BANK.values())), start, end if end < 2030 else place.NOW)
    return _dry(trees.all(), waters)
