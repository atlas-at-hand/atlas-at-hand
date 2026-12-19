"""Trees of Budapest: today's parks, woods and avenues, the woods of the hills and the plain before the towns, the
gardens of the palaces and the yards of the old suburbs."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Oak, lime, plane, chestnut and poplar are drawn round, and the pines of the hills and the cypress-like poplars narrow.
TREES = {"round": 0.82, "cypress": 0.08, "pine": 0.10}


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list) -> np.ndarray:
    trees = Planting(water, buildings, seed=1873)
    rng, add = trees.rng, trees.add
    trees.parks(green, TREES)
    for wood in geography["forests"]:
        shape, first, last = place.area(wood["area"]), place.year(wood["from"]), place.year(wood["to"])
        for x, y in scatter(shape, int(shape.area / 1600), rng):
            kind = rng.choice(list(TREES), p=list(TREES.values()))
            add(x, y, rng.uniform(12, 24), str(kind), first + int(rng.integers(0, 30)), last + int(rng.integers(-40, 60)))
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
        add(x, y, rng.uniform(5, 11), "round", int(rng.integers(1730, 1800)), int(rng.integers(1860, 1910)))
    trees.country(4500, TREES)
    return trees.all()
