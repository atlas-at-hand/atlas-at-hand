"""Trees of Rome: today's, the gardens of the ancient city, and the vineyards that filled the empty part inside the walls."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import outlines
from atlas.derivations.city.trees import Planting, scatter


def plant(green: list, avenues: list, geography: dict, river, buildings: list[Building]) -> np.ndarray:
    trees = Planting(river, buildings)
    rng, add = trees.rng, trees.add
    trees.parks(green, {"round": 0.62, "pine": 0.30, "cypress": 0.08})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        if garden["name"].startswith("Open"):
            continue
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        # Nero's park lasted a few years, so its trees came at once and went with it.
        brief = last - first < 30
        for x, y in scatter(shape, int(shape.area / (140 if brief else 260)), rng):
            kind = rng.choice(["pine", "cypress", "round"], p=[0.4, 0.35, 0.25])
            add(x, y, rng.uniform(9, 19), kind, first + (1 if brief else int(rng.integers(0, 25))), last + (0 if brief else int(rng.integers(0, 150))))
    # Courts and small gardens between the houses of the ancient city.
    city = outlines(geography["growth"])[-1][1]
    for x, y in scatter(city, 14_000, rng):
        kind = rng.choice(["round", "olive", "cypress", "pine"], p=[0.55, 0.15, 0.2, 0.1])
        add(x, y, rng.uniform(5, 11), kind, int(rng.integers(-500, 50)), int(rng.integers(420, 700)))
    trees.country()
    # Vineyards and villas filled the empty part inside the walls.
    inside = shapely.Point(700, -200).buffer(2300)
    for x, y in scatter(inside, 5200, rng):
        kind = rng.choice(["round", "olive", "pine", "cypress"], p=[0.5, 0.25, 0.1, 0.15])
        add(x, y, rng.uniform(5, 12), kind, int(rng.integers(560, 800)), int(rng.integers(1860, 1880)))
    return trees.all()
