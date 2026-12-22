"""Trees of Tyre: the gardens of the springs, the orchards of citrus in the plain, olives on the slopes, and today's parks and avenues.

Nobody mapped each, so they are laid out by chance. None stands in the water of its years.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry.base import BaseGeometry

from atlas.derivations.antioch.trees import country
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry

KINDS = {
    "garden": {"round": 0.55, "olive": 0.2, "palm": 0.15, "cypress": 0.1},
    "orchard": {"round": 1.0},
    "olives": {"olive": 1.0},
    "palms": {"palm": 0.8, "round": 0.2},
}
SIZES = {"round": (4, 9), "olive": (4, 6), "palm": (7, 14), "cypress": (8, 15)}


def plant(green: list, avenues: list, geography: dict, waters, towns: BaseGeometry, buildings: list[Building], standing: list[Building], heights: ground.Ground) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1124)
    rng = trees.rng
    trees.parks(green, {"round": 0.4, "palm": 0.35, "pine": 0.25})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        name = garden.get("kind", "garden")
        kinds = KINDS[name]
        size = (3.5, 5.5) if name == "orchard" else None
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            trees.add(x, y, rng.uniform(*(size or SIZES[kind])), kind, first + int(rng.integers(0, 15)), min(last + int(rng.integers(0, 15)), place.NOW))
    country(trees, geography, towns, standing, heights, since=place.here().first)
    return dry(trees.all(), waters)
