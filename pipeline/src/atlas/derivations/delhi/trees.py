"""Trees of Delhi: neem, pipal and banyan by the villages and wells, the Mughal gardens, the avenues of New Delhi, today's parks,
and thorny scrub on the Ridge."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Most are round: neem, pipal, banyan, jamun, mango. The palms are date palms by the river and in gardens.
GARDEN = {"round": 0.85, "cypress": 0.15}


def plant(green: list, avenues: list, geography: dict, ridge: BaseGeometry, waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1911)
    rng = trees.rng
    trees.parks(green, {"round": 0.94, "palm": 0.06})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(GARDEN), p=list(GARDEN.values()))
            trees.add(x, y, rng.uniform(6, 10) if kind == "cypress" else rng.uniform(7, 14), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    scrub(trees, ridge, waters)
    country(trees, ridge, waters)
    return trees.all()


def scrub(trees: Planting, ridge: BaseGeometry, waters, count: int = 2400) -> None:
    """Low thorny trees on the rock of the Ridge, thicker since it was planted and kept as forest after 1913."""
    rng = trees.rng
    shapely.prepare(ridge)
    (x0, y0, x1, y1) = ridge.bounds
    for x, y in rng.uniform((x0, y0), (x1, y1), (count * 3, 2)):
        if not ridge.contains(shapely.Point(x, y)):
            continue
        late = rng.random() < 0.55
        start, end = (int(rng.integers(1915, 1960)), place.NOW) if late else (-999, place.NOW if rng.random() < 0.6 else int(rng.integers(1000, 1900)))
        trees.add(x, y, rng.uniform(3.5, 7.5), "round", start, end)


def country(trees: Planting, ridge: BaseGeometry, waters, count: int = 2200) -> None:
    """Groups of trees by wells, shrines and villages among the fields, and palms by the river."""
    rng = trees.rng
    shapely.prepare(ridge)
    ages = waters.ages
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (count, 2))):
        if ridge.contains(shapely.Point(x, y)):
            continue
        for dx, dy in rng.normal(0, 30, (int(rng.integers(3, 11)), 2)):
            at = shapely.Point(x + dx, y + dy)
            start, end = (-999, int(rng.integers(-500, 1300))) if i % 4 == 0 else (int(rng.integers(-900, 1700)), int(rng.integers(1940, 2400)))
            # What was river grows no trees until it is land.
            if since := max((until for until, shape in ages if until > start and shape.contains(at)), default=None):
                start = since + int(rng.integers(5, 60))
            if end - start > 30:
                kind = "palm" if rng.random() < 0.08 else "round"
                trees.add(at.x, at.y, rng.uniform(7, 16), kind, start, min(end, place.NOW) if end < 2030 else place.NOW)
