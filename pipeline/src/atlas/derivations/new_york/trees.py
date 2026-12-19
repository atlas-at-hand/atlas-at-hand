"""Trees of New York: the forest of oak, chestnut and hickory that covered Mannahatta and the land around the harbour,
cleared for farms and then for the town, today's parks and the trees along the avenues. Parks on land won from the
rivers are young.

The forest is an estimate: groups of trees spread over the land of 1600, standing until the farms or the town took
their place. Planting keeps each tree only while no house stands on it.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.new_york.growth import Growth
from atlas.derivations.tokyo import waters as tokyo_waters

MIXED = {"round": 0.85, "pine": 0.15}
# The farms of the Dutch and English cleared most of the forest between these years.
CLEARED = (1640, 1820)


def plant(green: list, avenues: list, growth: Growth, gardens: list[dict], water_ages, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water_ages.today, buildings, seed=1609)
    rng = trees.rng
    # Parks on land won from the rivers after 1840 are mostly those of the old piers and rail yards, planted from the 1980s.
    early = water_ages.before(1840)
    shapely.prepare(early)
    old, new = [], []
    for shape, dense in green:
        (new if shape.intersection(early).area > 0.5 * shape.area else old).append((shape, dense))
    trees.parks(old, MIXED)
    for shape, dense in new:
        for x, y in scatter(shape, int(shape.area / dense), rng):
            trees.add(x, y, rng.uniform(7, 13), "round", int(rng.integers(1985, 2012)), place.NOW)
    trees.avenues(avenues)
    for garden in gardens:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 240)), rng):
            trees.add(x, y, rng.uniform(7, 15), "round", first + int(rng.integers(0, 15)), min(last + int(rng.integers(0, 20)), place.NOW))
    land = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF).difference(water_ages.before(1600))
    for x, y in scatter(land, 6000, rng):
        reached = growth.year(shapely.Point(x, y))
        cleared = int(rng.integers(*CLEARED))
        end = min(cleared, reached) if reached else cleared
        # Woods were kept longest on the rocky hills of the north and on the far shores.
        if rng.random() < 0.15:
            end = max(end, int(rng.integers(1820, 1890)))
        for dx, dy in rng.normal(0, 32, (int(rng.integers(6, 16)), 2)):
            kind = "pine" if rng.random() < 0.12 else "round"
            trees.add(x + dx, y + dy, rng.uniform(14, 24) if kind == "pine" else rng.uniform(12, 22), kind, 1300, end)
    return tokyo_waters.trees_on_land(water_ages, trees.all())
