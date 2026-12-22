"""Trees of Memphis: date palms along the Nile, its western arm and the villages, gardens of temples and palaces, and today's parks.

Where each tree stood is drawn by chance on the land that the flood watered, thickest near the water of its age. Before the
dams the open plain was under water every summer, so most trees stood on the banks and around the villages.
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

# Date palms, with sycamore figs, acacias and tamarisks between them.
GROVE = {"palm": 0.72, "round": 0.28}
# Groups of trees, how many metres from the river hardly any stand, and in which years each half of them began and ended.
GROUPS, FAR = 3400, 1500
AGES = (((-3099, 0), (-200, 900)), ((200, 1750), (1930, 2400)))
# Trees around each village, for a hundred metres of its radius.
AROUND = 46


def plant(green: list, geography: dict, valley: BaseGeometry, waters: Waters, buildings: list[Building]) -> np.ndarray:
    # A tree stands on land in its own years: _dry looks at the water of each age, so nothing is closed here for all of them.
    trees = Planting(shapely.Polygon(), buildings, seed=1912)
    rng = trees.rng
    kinds, shares = list(GROVE), list(GROVE.values())
    trees.parks(green, {"palm": 0.5, "round": 0.5})
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(kinds, p=[0.6, 0.4])
            trees.add(x, y, rng.uniform(6, 13), kind, first + int(rng.integers(0, 12)), min(last + int(rng.integers(0, 25)), place.NOW))
    old, now = waters.before(-1000), waters.today
    shapely.prepare([valley, old, now])
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))):
        at, (begun, ended) = shapely.Point(x, y), AGES[i % 2]
        if not valley.contains(at) or rng.random() < min(0.94, (old, now)[i % 2].distance(at) / FAR):
            continue
        _group(trees, x, y, 36, int(rng.integers(5, 14)), int(rng.integers(*begun)), int(rng.integers(*ended)), kinds, shares)
    for village in geography["villages"]:
        x, y = place.spot(village["at"])
        years = [place.year(year) for year, share in village["levels"] if share > 0]
        first, last = years[0], place.NOW if years[-1] > 1900 else years[-1] + 60
        for _ in range(int(AROUND * village["radius"] / 100 / 6)):
            turn, reach = rng.uniform(0, 2 * np.pi), village["radius"] * rng.uniform(0.85, 1.7)
            spot = x + np.cos(turn) * reach, y + np.sin(turn) * reach
            if valley.contains(shapely.Point(spot)):
                _group(trees, *spot, 20, 6, int(rng.integers(first, max(first + 1, min(first + 500, last - 80)))), last, kinds, shares)
    return _dry(trees.all(), waters)


def _group(trees: Planting, x: float, y: float, wide: float, count: int, start: int, end: int, kinds: list[str], shares: list[float]) -> None:
    rng = trees.rng
    for dx, dy in rng.normal(0, wide, (count, 2)):
        kind = rng.choice(kinds, p=shares)
        trees.add(x + dx, y + dy, rng.uniform(8, 15) if kind == "palm" else rng.uniform(5, 10), kind, start, end if end < 2030 else place.NOW)
