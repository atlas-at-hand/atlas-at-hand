"""Trees in the valley at Caral: the thicket of willows and cane along the Supe, the dry wood of huarango (a mesquite with deep roots)
between the fields and the terrace, fruit trees by the settlements, and the orchards of today.

Excavators' plant remains name these kinds. Where each tree stood is drawn by chance, and how the woods shrank is an estimate.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Square metres of the valley for each tree of the first woods, and until when they were cut, a few each century.
WOOD, CUT = 1500, (-2900, 1900)
# Square metres of the ground beside the river for each willow, and how far from the water that ground reaches.
THICKET, BANK = 260, 55
# Square metres of today's orchards for each tree on the map, fewer than there are.
ORCHARD = 420


def plant(orchards: list[shapely.Polygon], geography: dict, valley: BaseGeometry, river: BaseGeometry, wet: BaseGeometry, buildings: list[Building]) -> np.ndarray:
    trees = Planting(wet, buildings, seed=2001)
    rng = trees.rng
    bank = river.buffer(BANK).intersection(valley)
    for x, y in scatter(bank, int(bank.area / THICKET), rng):
        first = int(rng.integers(-3300, 1500)) if rng.random() < 0.35 else -3300
        trees.add(x, y, rng.uniform(4, 9), "round", first, place.NOW if rng.random() < 0.5 else int(rng.integers(1500, 1980)))
    for part in place.polygons(valley):
        for x, y in scatter(part, int(part.area / WOOD), rng):
            trees.add(x, y, rng.uniform(4, 8), "round", -3300, int(rng.integers(*CUT)))
    for grove in geography["groves"]:
        shape = place.area(grove["area"])
        for x, y in scatter(shape, int(shape.area / grove["spread"]), rng):
            trees.add(x, y, rng.uniform(4, 9), "round", place.year(grove["from"]) + int(rng.integers(0, 60)), place.year(grove["to"]))
    for shape in orchards:
        since = int(rng.integers(1965, 2012))
        for x, y in scatter(shape, int(shape.area / ORCHARD), rng):
            trees.add(x, y, rng.uniform(3, 6), "round", since, place.NOW)
    return trees.all()
