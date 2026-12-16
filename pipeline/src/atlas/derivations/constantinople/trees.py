"""Trees of Constantinople: today's, the gardens of palaces and sultans, and those between the houses in quieter centuries."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter


def plant(green: list, avenues: list, geography: dict, sea, buildings: list[Building]) -> np.ndarray:
    trees = Planting(sea, buildings, seed=1453)
    rng, add = trees.rng, trees.add
    trees.parks(green, {"round": 0.74, "pine": 0.14, "cypress": 0.12})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(["round", "cypress", "pine"], p=[0.6, 0.3, 0.1])
            add(x, y, rng.uniform(7, 17), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 60)), place.NOW))
    # Orchards and courts between the houses, more of them while the city was thinly settled.
    walled = shapely.union_all([place.area(e["area"]) for e in geography["byzantine"]])
    for count, (from_, to), (until, last) in ((9_000, (560, 900), (1080, 1500)), (9_000, (1205, 1320), (1470, 1650)), (9_000, (1480, 1700), (1870, 1965))):
        for x, y in scatter(walled, count, rng):
            kind = rng.choice(["round", "olive", "cypress", "pine"], p=[0.72, 0.1, 0.14, 0.04])
            add(x, y, rng.uniform(5, 12), kind, int(rng.integers(from_, to)), int(rng.integers(until, last)))
    trees.country(5200)
    return trees.all()
