"""Trees of Tunis and Carthage: today's parks and the avenues of the ville nouvelle, the gardens and palm groves drawn
in content/tunis/geography.yaml, the olive groves on the plain and the hills, and the trees in the courts of the old
houses.

Nobody mapped each grove, so they are laid out by chance on plots inside the drawn areas (fez/trees.py), each lasting
until today's houses reach it. A tree in the court of a house lasts as long as the house.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry
from atlas.derivations.fez.trees import _near, courts, groves

# The gardens of the plain: oranges, lemons, pomegranates and figs, with date palms and cypresses here and there.
GARDEN = {"round": 0.7, "palm": 0.15, "olive": 0.1, "cypress": 0.05}


def plant(green: list, avenues: list, geography: dict, waters, buildings: list[Building], standing: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=814)
    rng = trees.rng
    trees.parks(green, {"round": 0.4, "pine": 0.35, "palm": 0.15, "olive": 0.1})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = "palm" if rng.random() < garden.get("palms", 0.1) else "cypress" if rng.random() < 0.1 else "round"
            trees.add(x, y, rng.uniform(6, 13), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    near = _near(standing)
    orchards = _areas(geography["orchards"])
    groves(trees, orchards, near, GARDEN, angle=31.0, poplars=0.3, first=(place.here().first, 0.4))
    olives = _areas(geography["olives"]).difference(orchards)
    groves(trees, olives, near, {"olive": 1.0}, angle=-10.0, poplars=0.0, first=(place.here().first, 0.35))
    rows = dry(trees.all(), waters)
    return np.concatenate([rows, courts(buildings, np.random.default_rng(1229))])


def _areas(entries: list) -> BaseGeometry:
    return shapely.union_all([place.area(points) for points in entries]) if entries else shapely.Polygon()
