"""Trees of Moscow: today's parks, woods and avenues, the forest before the town, and the gardens of its estates."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Birch, lime, oak and maple are drawn round, and spruce and fir as narrow cones.
NORTHERN = {"round": 0.78, "cypress": 0.14, "pine": 0.08}


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list) -> np.ndarray:
    trees = Planting(water, buildings, seed=1147)
    rng, add = trees.rng, trees.add
    trees.parks(green, NORTHERN)
    for wood in geography["forests"]:
        shape, last = place.area(wood["area"]), place.year(wood["to"])
        for x, y in scatter(shape, int(shape.area / 1800), rng):
            kind = rng.choice(list(NORTHERN), p=list(NORTHERN.values()))
            add(x, y, rng.uniform(12, 24), str(kind), -1100, last + int(rng.integers(-60, 120)))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 16), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    # Apple trees, limes and birches in the gardens inside the blocks, more of them away from the middle.
    for shape, start in yards:
        middle = shape.representative_point()
        spread = 110 if np.hypot(middle.x, middle.y) > 2600 else 170
        for x, y in scatter(shape, max(1, round(shape.area / spread)), rng):
            add(x, y, rng.uniform(5, 13), "round", start + int(rng.integers(5, 30)), place.NOW)
    # Orchards and birches in the yards of the wooden town.
    for x, y in scatter(place.area(geography["orchards"]["area"]), 9000, rng):
        add(x, y, rng.uniform(5, 12), "round", int(rng.integers(1350, 1700)), int(rng.integers(1830, 1930)))
    trees.country(5000, NORTHERN)
    return trees.all()
