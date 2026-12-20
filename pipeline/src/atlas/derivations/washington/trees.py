"""Trees of Washington: today's parks and woods, the elms of the Mall and the avenues, the cherry trees by the Tidal
Basin, the gardens of the old houses, and the forest that covered the land before the plantations."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Oaks, tulip trees and elms, with a few pines on the poorer ground.
EASTERN = {"round": 0.9, "pine": 0.1}


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1912)
    rng, add = trees.rng, trees.add
    trees.parks(green, EASTERN)
    for wood in geography["forests"]:
        shape, first, last = place.area(wood["area"]), place.year(wood["from"]), place.year(wood["to"])
        for x, y in scatter(shape, int(shape.area / wood.get("spread", 900)), rng):
            add(x, y, rng.uniform(12, 24), "round" if rng.random() < 0.9 else "pine", first, min(last + int(rng.integers(0, 30)), place.NOW))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        low, high = garden.get("heights", [7, 16])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(low, high), "round", first + int(rng.integers(0, 15)), min(last + int(rng.integers(0, 20)), place.NOW))
    trees.country(9000, EASTERN)
    return trees.all()
