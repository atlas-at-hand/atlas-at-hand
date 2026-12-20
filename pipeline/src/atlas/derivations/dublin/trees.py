"""Trees of Dublin: today's parks and streets, the old woods, the gardens and squares, and the orchards around the town."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

NORTHERN = {"round": 0.96, "pine": 0.04}
# Orchards of the abbeys and of the medieval suburbs, and those of the 17th and 18th century: how many trees, the years
# they were planted between and the years they were cut down between.
ORCHARDS = ((2_000, (1150, 1300), (1540, 1700)), (3_000, (1650, 1720), (1760, 1850)))


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1592)
    rng, add = trees.rng, trees.add
    trees.parks(green, NORTHERN)
    for wood in geography["forests"]:
        shape, last = place.area(wood["area"]), place.year(wood["to"])
        for x, y in scatter(shape, int(shape.area / 2600), rng):
            add(x, y, rng.uniform(10, 20), "round", -1100, last + int(rng.integers(0, 250)))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 16), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    for count, (from_, to), (until, last) in ORCHARDS:
        for x, y in scatter(place.area(geography["orchards"]["area"]), count, rng):
            add(x, y, rng.uniform(4, 10), "round", int(rng.integers(from_, to)), int(rng.integers(until, last)))
    trees.country(7000, NORTHERN)
    return trees.all()
