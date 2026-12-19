"""Trees of Hangzhou: Beijing's rules (beijing/trees.py), but the woods on the hills around the lake stand at every date.

The hills of the lake, with their temples and tea gardens, were wooded long before today's parks, so a tree of today's
woods on ground higher than HILL metres stands from the city's first year. Lower down it stands from 1890, as in
Beijing, since the plain was fields.
"""

from __future__ import annotations

import numpy as np

from atlas.derivations.beijing.trees import ALTARS, COUNTRY, PARKS
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

HILL = 22


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building], heights: ground.Ground) -> np.ndarray:
    trees = Planting(water, buildings, seed=1420)
    rng = trees.rng
    for shape, dense in green:
        near = float(np.hypot(*shape.centroid.coords[0])) < 6000
        points = scatter(shape, int(shape.area / ((dense if near else dense * 2.2) * 1.8)), rng)
        if not len(points):
            continue
        high = heights.at(*np.asarray(points).T) > HILL
        for (x, y), old in zip(points, high):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(13, 22) if kind == "pine" else rng.uniform(8, 16), kind, place.here().first if old else 1890, place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        kinds = ALTARS if "Temple" in garden["name"] else PARKS
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            trees.add(x, y, rng.uniform(10, 18) if kind == "pine" else rng.uniform(8, 15), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    trees.country(2400, COUNTRY)
    return trees.all()
