"""Trees of Florence: today's parks and avenues, the gardens of the Medici and of the convents, and the olives and cypresses of
the hills around the city. Their places are drawn by chance."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Olives, cypresses, stone pines and broad trees such as oaks, planes and fruit trees.
COUNTRY = {"olive": 0.5, "round": 0.28, "cypress": 0.18, "pine": 0.04}
PARKS = {"round": 0.6, "cypress": 0.2, "pine": 0.12, "olive": 0.08}
WOODS = {"round": 0.86, "cypress": 0.1, "pine": 0.04}
HEIGHTS = {"olive": (3.5, 6), "pine": (9, 17), "cypress": (8, 18), "round": (6, 16)}


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings)
    rng, add = trees.rng, trees.add
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        kinds = WOODS if garden.get("wood") else PARKS
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            add(x, y, rng.uniform(*HEIGHTS[kind]), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 6)), place.NOW))
    trees.country(4200, COUNTRY)
    return trees.all()
