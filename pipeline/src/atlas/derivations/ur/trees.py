"""Trees around Ur and Nasiriyah: the date palms along the rivers and canals, the gardens, and today's parks.

Where each palm stood is drawn by chance, thickest near the water of its age. Between the end of the city and our time the plain
around the mound was nearly bare, and palms grew along the new Euphrates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.trees import GROVE, _dry
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.trees import Planting, scatter

# Groups of palms tried, and how far in metres they reach from the water of their age.
GROUPS, FAR = 4200, 900


def plant(green: list, geography: dict, valley: BaseGeometry, waters: Waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(shapely.Polygon(), buildings, seed=2047)
    rng = trees.rng
    trees.parks(green, {"palm": 0.5, "round": 0.5})
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(GROVE), p=[0.85, 0.15])
            trees.add(x, y, rng.uniform(7, 15), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    moved = place.year(geography["river"]["old"]["until"])
    ancient, middle, now = waters.before(-2050), waters.before(-560), waters.today
    shapely.prepare([valley, ancient, middle, now])
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))):
        at, age = shapely.Point(x, y), i % 3
        river = (ancient, middle, now)[age]
        if not valley.contains(at) or rng.random() < min(1.0, 0.25 + river.distance(at) / FAR):
            continue
        if age == 0:
            start, end = int(rng.integers(-2900, -2100)), int(rng.integers(-1750, -1600))
        elif age == 1:
            start, end = int(rng.integers(-1400, -600)), int(rng.integers(moved - 60, moved + 40))
        else:
            start, end = int(rng.integers(moved, 1800)), int(rng.integers(1950, 2300))
        for dx, dy in rng.normal(0, 32, (int(rng.integers(6, 15)), 2)):
            kind = rng.choice(list(GROVE), p=list(GROVE.values()))
            trees.add(x + dx, y + dy, rng.uniform(9, 16) if kind == "palm" else rng.uniform(4, 9), kind, start, end if end < 2030 else place.NOW)
    return _dry(trees.all(), waters)
