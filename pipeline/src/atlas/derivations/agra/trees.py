"""Trees of Agra: neem, pipal and mango by the villages and wells, the cypresses and fruit trees of the Mughal gardens,
the avenues of the cantonment, and today's parks. Delhi's rules (delhi/trees.py), without its rocky Ridge."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import country, dry, roadside

# Most are round: neem, pipal, banyan, mango. The tall cypresses line the channels of the charbaghs.
GARDEN = {"round": 0.8, "cypress": 0.2}


def plant(green: list, avenues: list, geography: dict, waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1526)
    rng = trees.rng
    trees.parks(green, {"round": 0.94, "palm": 0.06})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(GARDEN), p=list(GARDEN.values()))
            trees.add(x, y, rng.uniform(6, 10) if kind == "cypress" else rng.uniform(7, 13), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 30)), place.NOW))
    roadside(trees, geography)
    country(trees, shapely.Polygon(), waters)
    return dry(trees.all(), waters)
