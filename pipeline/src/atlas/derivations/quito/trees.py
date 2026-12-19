"""Trees of Quito: the eucalyptus that García Moreno brought in 1865 and that covers the slopes of Pichincha and the
Panecillo today, the parks, the gardens of the convents, and the native trees of the valley before fields and fuel took
most of them."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.cusco.trees import PARKS, WOODS

# The first eucalyptus around the city, planted from seed brought from Australia.
EUCALYPTUS = 1870
# Above this height, as the ground stores it (quito/__init__.py), only the grass of the páramo grows.
PARAMO = 3560.0


def plant(green: list, geography: dict, waters, buildings: list[Building], heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1822)
    rng = trees.rng
    for shape, dense in green:
        woods = dense >= 230
        kinds = WOODS if woods else PARKS
        for x, y in scatter(shape, int(shape.area / (dense * (0.8 if woods else 1.4))), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            tall = rng.uniform(14, 28) if kind == "cypress" else rng.uniform(7, 13)
            first = EUCALYPTUS + int(rng.integers(10, 100)) if woods else 1890 + int(rng.integers(0, 70))
            trees.add(x, y, tall, kind, first, place.NOW)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            trees.add(x, y, rng.uniform(6, 12), "round", first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW))
    native(trees, heights, geography)
    return trees.all()


def native(trees: Planting, heights, geography: dict, count: int = 2600) -> None:
    """Groups of alder, arrayán and pumamaqui in the valley, the ravines and the lower slopes, fewer as fields took them."""
    rng = trees.rng
    spots = rng.uniform(-place.HALF, place.HALF, (count, 2))
    streams = shapely.union_all([place.line(s["points"]) for s in geography["streams"]])
    # More of them along the streams and in the ravines.
    lines = [line for line in shapely.get_parts(streams)]
    along = [line.interpolate(rng.uniform(0, line.length)) for line in lines for _ in range(int(line.length / 120))]
    spots = np.vstack([spots, np.array([[p.x, p.y] for p in along]).reshape(-1, 2)])
    ground = heights.at(spots[:, 0], spots[:, 1])
    for (x, y), z in zip(spots, ground, strict=True):
        if z > PARAMO:
            continue
        early = rng.random() < 0.5
        for dx, dy in rng.normal(0, 22, (int(rng.integers(3, 10)), 2)):
            start, end = (-1600, int(rng.integers(1300, 1900))) if early else (int(rng.integers(-1500, 1600)), int(rng.integers(1900, 2030)))
            trees.add(x + dx, y + dy, rng.uniform(4, 9), "round", start, min(end, place.NOW))
