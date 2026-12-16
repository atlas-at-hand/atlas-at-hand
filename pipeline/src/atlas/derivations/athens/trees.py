"""Trees of Athens: today's, the olive groves of the plain, sacred groves, and those between the houses in quieter centuries."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Attica is dry, so its countryside has fewer broad trees than Rome's.
ATTIC = {"round": 0.36, "olive": 0.42, "pine": 0.17, "cypress": 0.05}
HEIGHTS = {"olive": (3.5, 6.5), "pine": (7, 14), "cypress": (8, 16), "round": (6, 13)}


def plant(green: list, avenues: list, geography: dict, sea, rock, buildings: list[Building]) -> np.ndarray:
    trees = Planting(sea, buildings, seed=1834)
    rng, add = trees.rng, trees.add
    trees.parks([(part, dense * 1.5) for shape, dense in green for part in place.polygons(shape.difference(rock))], {"round": 0.4, "pine": 0.38, "cypress": 0.1, "olive": 0.12})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last, kinds = place.year(garden["from"]), place.year(garden["to"]), garden["trees"]
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            add(x, y, rng.uniform(*HEIGHTS[kind]), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 12)), place.NOW))
    # Courts and gardens between the houses, more of them while the city was thinly settled.
    town = shapely.union_all([place.area(e["area"]) for e in geography["ancient"] if e["name"] not in ("Piraeus", "Akte", "Phaleron", "Acropolis")]).difference(rock)
    for count, (from_, to), (until, last) in ((1_800, (-700, -300), (-100, 260)), (2_600, (280, 800), (1050, 1500)), (3_000, (1300, 1700), (1840, 1930))):
        for x, y in scatter(town, count, rng):
            kind = rng.choice(["round", "olive", "cypress"], p=[0.5, 0.32, 0.18])
            add(x, y, rng.uniform(*HEIGHTS[kind]), kind, int(rng.integers(from_, to)), int(rng.integers(until, last)))
    trees.country(3800, ATTIC)
    return trees.all()
