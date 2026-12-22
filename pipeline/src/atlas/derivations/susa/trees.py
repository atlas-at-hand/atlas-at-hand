"""Trees of Susa: the thickets of poplars and tamarisks along the Karkheh and the Dez, palms and willows by the Shaur, the gardens of the
kings, orchards near the city of each age, and today's parks and avenues.

A strip of forest along the Karkheh is a national park today. Where each tree stood is drawn by chance, thickest near the water.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.trees import _dry
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.trees import Planting, scatter

GARDEN = {"round": 0.62, "palm": 0.24, "cypress": 0.14}
# Euphrates poplars, willows and tamarisks of the thickets, and what people planted by the small river and the canals.
THICKET = {"round": 0.92, "cypress": 0.08}
BANK = {"round": 0.62, "palm": 0.38}
# Groups of trees for the thickets and for the rest of the plain, and how far from the water, in metres, they grow thin.
THICKETS, GROUPS, NEAR, FAR = 5200, 3400, 420, 1500


def plant(green: list, geography: dict, valley: BaseGeometry, rivers: BaseGeometry, large: BaseGeometry, waters: Waters, buildings: list[Building], avenues: list) -> np.ndarray:
    # A tree stands on land in its own years: _dry looks at the water of each age, so nothing is closed here for all of them.
    trees = Planting(shapely.Polygon(), buildings, seed=1901)
    rng = trees.rng
    trees.parks(green, {"round": 0.6, "palm": 0.25, "pine": 0.15})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        kinds = garden.get("trees", GARDEN)
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            gone = int(rng.integers(0, 20))  # A garden left alone dies over some years, and a burned one at once.
            trees.add(x, y, rng.uniform(8, 15) if kind in ("palm", "cypress") else rng.uniform(5, 10), kind,
                      first + int(rng.integers(0, max(1, min(20, (last - first) // 3)))), min(last + (0 if garden.get("burned") else gone), place.NOW))
    shapely.prepare([valley, rivers, large])
    first = place.here().first
    for x, y in rng.uniform(-place.HALF, place.HALF, (THICKETS, 2)):
        away = large.distance(shapely.Point(x, y))
        if away > NEAR * 2.2 or rng.random() < min(0.94, away / NEAR):
            continue
        for dx, dy in rng.normal(0, 40, (int(rng.integers(6, 15)), 2)):
            trees.add(x + dx, y + dy, rng.uniform(3.5, 9), str(rng.choice(list(THICKET), p=list(THICKET.values()))), first, place.NOW)
    for x, y in rng.uniform(-place.HALF, place.HALF, (GROUPS, 2)):
        at = shapely.Point(x, y)
        if not valley.contains(at) or rng.random() < min(0.95, rivers.distance(at) / FAR):
            continue
        start = int(rng.integers(first, 1900))
        end = start + int(rng.integers(500, 2600))
        for dx, dy in rng.normal(0, 34, (int(rng.integers(4, 11)), 2)):
            kind = str(rng.choice(list(BANK), p=list(BANK.values())))
            trees.add(x + dx, y + dy, rng.uniform(8, 14) if kind == "palm" else rng.uniform(4, 9), kind, start, end if end < 1960 else place.NOW)
    return _dry(trees.all(), waters)
