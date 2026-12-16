"""Trees of Paris: today's parks and streets, the old royal forests, the gardens, and the vineyards and orchards around the town."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

NORTHERN = {"round": 0.95, "pine": 0.05}


def plant(green: list, avenues: list, geography: dict, river, buildings: list[Building]) -> np.ndarray:
    trees = Planting(river, buildings, seed=1253)
    rng, add = trees.rng, trees.add
    forests = shapely.union_all([place.area(w["area"]) for w in geography["forests"]])
    shapely.prepare(forests)
    old = [(shape, dense) for shape, dense in green if forests.contains(shape.centroid)]
    trees.parks([g for g in green if not forests.contains(g[0].centroid)], NORTHERN)
    for shape, dense in old:
        for x, y in scatter(shape, int(shape.area / (dense * 1.7)), rng):
            add(x, y, rng.uniform(10, 20), "round", -1100, place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 15), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    # Orchards and gardens between the houses and close around the town, until it grew over them.
    for count, (from_, to), (until, last) in ((4_000, (-100, 300), (900, 1250)), (6_000, (1000, 1250), (1650, 1850))):
        for x, y in scatter(place.area(geography["orchards"]["area"]), count, rng):
            add(x, y, rng.uniform(4, 10), "round", int(rng.integers(from_, to)), int(rng.integers(until, last)))
    trees.country(7500, NORTHERN)
    return trees.all()
