"""Trees of Siena: today's parks and avenues, the orchards inside the walls, and the woods, olives and cypresses of the hills.
Their places are drawn by chance."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Olives, cypresses, stone pines and broad trees such as oaks and fruit trees.
COUNTRY = {"olive": 0.45, "round": 0.33, "cypress": 0.19, "pine": 0.03}
ORCHARDS = {"olive": 0.55, "round": 0.35, "cypress": 0.1}
PARKS = {"round": 0.62, "cypress": 0.2, "pine": 0.14, "olive": 0.04}
WOODS = {"round": 0.92, "cypress": 0.05, "pine": 0.03}
HEIGHTS = {"olive": (3.5, 6), "pine": (9, 17), "cypress": (8, 18), "round": (6, 15)}


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings)
    rng, add = trees.rng, trees.add
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        kinds = {"wood": WOODS, "park": PARKS}.get(garden.get("trees"), ORCHARDS)
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            add(x, y, rng.uniform(*HEIGHTS[kind]), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 6)), place.NOW))
    trees.country(4200, COUNTRY)
    return trees.all()
