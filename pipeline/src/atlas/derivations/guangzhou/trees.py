"""Trees of Guangzhou: banyans, camphor trees and kapoks as round trees, palms along the water, and pines on the hills.

The woods on Yuexiu Hill and the hills of Baiyun stand at every date, as Hangzhou's do (hangzhou/trees.py). Lower down
the trees of today's parks stand from 1950. No tree stands where the river of its years was (xian/trees.py).
"""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import ground, place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.xian.trees import dry

HILLS = {"round": 0.72, "pine": 0.28}
PARKS = {"round": 0.86, "palm": 0.14}
FRUIT = {"round": 0.94, "palm": 0.06}
# Higher than this, in metres, the ground is a hill with woods.
HILL = 24
# Groves of litchi, longan and banana by the farms, until the city reached them.
GROVES = 1700


def plant(green: list, avenues: list, geography: dict, water: shores.Waters, buildings: list[Building], heights: ground.Ground) -> np.ndarray:
    trees = Planting(water.today, buildings, seed=1059)
    rng = trees.rng
    for shape, dense in green:
        near = float(np.hypot(*shape.centroid.coords[0])) < 5000
        points = scatter(shape, int(shape.area / (dense * (1.8 if near else 4.2))), rng)
        if not len(points):
            continue
        high = heights.at(*np.asarray(points).T) > HILL
        for (x, y), old in zip(points, high.tolist(), strict=True):
            kinds = HILLS if old else PARKS
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            trees.add(x, y, rng.uniform(9, 17), kind, place.here().first if old else 1950 + int(rng.integers(0, 45)), place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(8, 17), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW))
    for x, y in rng.uniform(-place.HALF, place.HALF, (GROVES, 2)):
        start, end = int(rng.integers(place.here().first, 1400)), int(rng.integers(1955, 2000))
        for dx, dy in rng.normal(0, 38, (int(rng.integers(4, 11)), 2)):
            kind = rng.choice(list(FRUIT), p=list(FRUIT.values()))
            trees.add(x + dx, y + dy, rng.uniform(6, 12), kind, start, end)
    return dry(trees.all(), water.ages)
