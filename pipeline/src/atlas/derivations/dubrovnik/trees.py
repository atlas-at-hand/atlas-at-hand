"""Trees of Dubrovnik: the macchia and pines of Lokrum, the pines and cypresses of Petka, Gradac and Srđ, olives on the terraces, orchards of the villas.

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
    "wood": {"round": 0.62, "pine": 0.22, "cypress": 0.08, "olive": 0.08},
    "pines": {"pine": 0.7, "cypress": 0.2, "round": 0.1},
    "garden": {"round": 0.6, "cypress": 0.18, "olive": 0.12, "palm": 0.1},
    "olives": {"olive": 0.92, "cypress": 0.08},
}
SIZES = {"round": (4, 9), "olive": (3.5, 6), "palm": (5, 10), "cypress": (8, 15), "pine": (8, 16)}
# Square metres for each tree of today's woods, which are thin and low on the limestone. In the scrub they stand further apart.
THIN = 1.7


def plant(green: list, geography: dict, waters, towns: BaseGeometry, buildings: list[Building], standing: list[Building], heights: ground.Ground) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1023)
    rng = trees.rng
    for shape, dense in green:
        for x, y in scatter(shape, int(shape.area / (dense * THIN)), rng):
            kind = str(rng.choice(["pine", "cypress", "round", "olive"], p=[0.42, 0.13, 0.35, 0.1]))
            # The bare slopes were planted with pines under Austria and after, and the terraces grew over when people left the fields.
            trees.add(x, y, rng.uniform(*SIZES[kind]) * 0.85, kind, int(rng.integers(1880, 1985)), place.NOW)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        kinds = KINDS[garden["kind"]]
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            trees.add(x, y, rng.uniform(*SIZES[kind]), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 25)), place.NOW))
    country(trees, geography, towns, standing, heights, since=place.here().first)
    return dry(trees.all(), waters)
