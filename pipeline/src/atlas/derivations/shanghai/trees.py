"""Trees of Shanghai: Beijing's rules (beijing/trees.py) with hardly any pines, and plane trees along the avenues of the French concession."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

KINDS = {"round": 0.94, "pine": 0.06}
# Today's parks show from here on. Those that are older are gardens in the geography.
PARKS_FROM = 1958


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1843)
    rng = trees.rng
    for shape, dense in green:
        far = float(np.hypot(*shape.centroid.coords[0]))
        for x, y in scatter(shape, int(shape.area / (dense * (1.5 if far < 5000 else 3.4))), rng):
            kind = rng.choice(list(KINDS), p=list(KINDS.values()))
            trees.add(x, y, rng.uniform(8, 15), kind, PARKS_FROM + int(rng.integers(0, 45)), place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(KINDS), p=list(KINDS.values()))
            trees.add(x, y, rng.uniform(8, 15), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 12)), place.NOW))
    trees.country(2600, {"round": 1.0})
    return trees.all()
