"""Trees of Warsaw: today's parks, woods and avenues, the forests of pine and oak before the town, the royal and
magnates' gardens and the yards of the suburbs."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Oak, lime, maple, chestnut and poplar are drawn round, and the pines of the sandy terraces narrow.
TREES = {"round": 0.72, "pine": 0.28}
# Warsaw's parks and woods are large, so their trees stand further apart than the shared density, which keeps the tiles small.
SPARSER = 1.6


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list) -> np.ndarray:
    trees = Planting(water, buildings, seed=1596)
    rng, add = trees.rng, trees.add
    trees.parks([(shape, dense * SPARSER) for shape, dense in green], TREES)
    for wood in geography["forests"]:
        shape, first, last = place.area(wood["area"]), place.year(wood["from"]), place.year(wood["to"])
        for x, y in scatter(shape, int(shape.area / (1600 * SPARSER)), rng):
            kind = rng.choice(list(TREES), p=list(TREES.values()))
            add(x, y, rng.uniform(12, 24), str(kind), first + int(rng.integers(0, 30)), min(last + int(rng.integers(-40, 60)), place.NOW))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 16), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    # Fruit trees and acacias in the yards inside the blocks.
    for shape, start in yards:
        middle = shape.representative_point()
        spread = 120 if np.hypot(middle.x, middle.y) > 2500 else 200
        for x, y in scatter(shape, max(1, round(shape.area / spread)), rng):
            add(x, y, rng.uniform(5, 12), "round", start + int(rng.integers(5, 30)), place.NOW)
    # Gardens and orchards of the suburbs before the tenements.
    for x, y in scatter(place.area(geography["orchards"]), 6000, rng):
        add(x, y, rng.uniform(5, 11), "round", int(rng.integers(1650, 1780)), int(rng.integers(1850, 1910)))
    trees.country(2500, TREES)
    return trees.all()
