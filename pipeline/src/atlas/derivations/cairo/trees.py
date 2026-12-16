"""Trees of Cairo: date palms and figs along the river and between the fields, the gardens of sultans and pashas, and today's parks."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Palms stand in groves. The round ones are sycamore figs, acacias and, since the 19th century, banyans and poincianas.
GROVE = {"palm": 0.72, "round": 0.28}


def plant(green: list, avenues: list, geography: dict, valley: BaseGeometry, waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1805)
    rng = trees.rng
    trees.parks(green, {"round": 0.72, "palm": 0.28})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(GROVE), p=[0.45, 0.55])
            trees.add(x, y, rng.uniform(7, 15), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    groves(trees, valley, waters)
    return trees.all()


def groves(trees: Planting, valley: BaseGeometry, waters, count: int = 2600) -> None:
    """Groups of palms, thicker beside the villages of later times than in the first fields. None in the desert."""
    rng = trees.rng
    shapely.prepare(valley)
    ages = waters.ages
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (count, 2))):
        if not valley.contains(shapely.Point(x, y)):
            continue
        for dx, dy in rng.normal(0, 38, (int(rng.integers(4, 15)), 2)):
            at = shapely.Point(x + dx, y + dy)
            if not valley.contains(at):
                continue
            start, end = (-2699, int(rng.integers(-900, 900))) if i % 3 == 0 else (int(rng.integers(-2600, 1500)), int(rng.integers(1940, 2400)))
            # What was river grows no trees until it is land.
            if since := max((until for until, shape in ages if until > start and shape.contains(at)), default=None):
                start = since + int(rng.integers(5, 60))
            if end - start > 30:
                kind = rng.choice(list(GROVE), p=list(GROVE.values()))
                trees.add(at.x, at.y, rng.uniform(7, 15) if kind == "palm" else rng.uniform(6, 13), kind, start, min(end, place.NOW) if end < 2030 else place.NOW)
