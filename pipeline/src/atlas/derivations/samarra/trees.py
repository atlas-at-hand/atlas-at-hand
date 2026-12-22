"""Trees of Samarra: the date palms on the low land of the Tigris, the gardens of the palaces, and today's orchards and parks.

Where each palm stood is drawn by chance inside the land that the river waters, thickest near the water. The caliphs had palms brought to
the west bank, so that bank is greenest in their time.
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

# Date palms stand in groves, with pomegranates, figs and citrus under them.
GROVE = {"palm": 0.8, "round": 0.2}
# Groups of palms, and how far from the river most of them stand, in metres.
GROUPS, FAR = 3400, 2400
# The years in which groups were planted and when they went, and the share of the groups that each takes: the caliphs' gardens, the towns
# of the middle ages, and today's.
AGES = (((560, 830, 1000, 1300), 0.2), ((836, 850, 892, 1000), 0.3), ((1250, 1800, 1890, 1990), 0.2), ((1890, 1985, 2100, 2400), 0.3))


def plant(green: list, avenues: list, geography: dict, valley: BaseGeometry, waters: Waters, buildings: list[Building]) -> np.ndarray:
    # A tree stands on land in its own years: _dry looks at the water of each age, so nothing is closed here for all of them.
    trees = Planting(shapely.Polygon(), buildings, seed=836)
    rng = trees.rng
    trees.parks(green, {"palm": 0.5, "round": 0.5})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(GROVE), p=[0.65, 0.35])
            trees.add(x, y, rng.uniform(7, 15), kind, first + int(rng.integers(0, 6)), min(last + int(rng.integers(0, 30)), place.NOW))
    river = waters.ages[0][1]
    shapely.prepare([valley, river])
    ages, shares = zip(*AGES, strict=True)
    for x, y in rng.uniform(-place.HALF, place.HALF, (GROUPS, 2)):
        at = shapely.Point(x, y)
        if not valley.contains(at) or rng.random() < min(0.93, river.distance(at) / FAR):
            continue
        a, b, c, d = ages[int(rng.choice(len(ages), p=shares))]
        start, end = int(rng.integers(a, b)), int(rng.integers(c, d))
        for dx, dy in rng.normal(0, 40, (int(rng.integers(6, 17)), 2)):
            kind = rng.choice(list(GROVE), p=list(GROVE.values()))
            if valley.contains(shapely.Point(x + dx, y + dy)):
                trees.add(x + dx, y + dy, rng.uniform(9, 16) if kind == "palm" else rng.uniform(5, 10), kind, start, end if end < 2030 else place.NOW)
    return _dry(trees.all(), waters)
