"""Trees of Lahore: the Mughal gardens, the avenues of the Mall, today's parks, and groves by the villages and wells."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import GARDEN, country, dry, roadside


def plant(green: list, avenues: list, geography: dict, waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1641)
    rng = trees.rng
    trees.parks(green, {"round": 0.92, "palm": 0.08})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(GARDEN), p=list(GARDEN.values()))
            trees.add(x, y, rng.uniform(6, 10) if kind == "cypress" else rng.uniform(7, 14), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    roadside(trees, geography)
    country(trees, shapely.Polygon(), waters)
    return dry(trees.all(), waters)
