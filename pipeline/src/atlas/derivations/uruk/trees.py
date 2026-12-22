"""Trees around Uruk and al-Khidhr: the date palms along the rivers and canals, the gardens, and today's parks.

Where each palm stood is drawn by chance, thickest near the water of its age. After the city ended the plain around the mounds was
nearly bare, and palms grew along the new Euphrates.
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
GROUPS, FAR = 6500, 700
# The ages of the plain: a year whose water its palms stand by, and the years in which they came and went.
AGES = ((-3200, (-3700, -3000), (-2600, -2100)), (-2050, (-2600, -2050), (-1760, -1650)), (-560, (-720, -500), (0, 260)), (None, (1650, 1900), (1950, 2300)))


def plant(green: list, geography: dict, valley: BaseGeometry, waters: Waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(shapely.Polygon(), buildings, seed=2023)
    rng = trees.rng
    trees.parks(green, {"palm": 0.5, "round": 0.5})
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(GROVE), p=[0.85, 0.15])
            trees.add(x, y, rng.uniform(7, 15), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    rivers = [waters.today if year is None else waters.before(year) for year, *_ in AGES]
    shapely.prepare([valley, *rivers])
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))):
        at, (_, came, went), river = shapely.Point(x, y), AGES[i % len(AGES)], rivers[i % len(AGES)]
        if not valley.contains(at) or rng.random() < min(1.0, 0.25 + river.distance(at) / FAR):
            continue
        start, end = int(rng.integers(*came)), int(rng.integers(*went))
        for dx, dy in rng.normal(0, 32, (int(rng.integers(6, 15)), 2)):
            kind = rng.choice(list(GROVE), p=list(GROVE.values()))
            trees.add(x + dx, y + dy, rng.uniform(9, 16) if kind == "palm" else rng.uniform(4, 9), kind, start, end if end < 2030 else place.NOW)
    return _dry(trees.all(), waters)
