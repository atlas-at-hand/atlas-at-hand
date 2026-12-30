"""Trees around Oxford: the king's forest on the hills in the east, the willows of the rivers' meadows, the gardens of the friars and
the colleges, and today's parks and avenues."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import DANISH, Planting, Woods, scatter

# Oak and beech are drawn round.
WOOD = {"round": 0.93, "birch": 0.07}
# Metres between the willows along a bank, on average.
WILLOWS = 70


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, banks: list[shapely.LineString], buildings: list[Building], yards: list) -> tuple[np.ndarray, np.ndarray]:
    """Single trees, and stands of trees in the woods."""
    trees, woods = Planting(water, buildings, seed=1621), Woods(spacing=95)
    rng, add = trees.rng, trees.add
    # Meadows and lawns with a few trees, and woods.
    trees.parks([(shape, dense * (3.5 if dense >= 420 else 1.7)) for shape, dense in green], DANISH)
    for wood in geography["forests"]:
        woods.close(trees, place.area(wood["area"]), WOOD, place.year(wood["from"]), place.year(wood["to"]))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(6, 15), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    for shape, start in yards:
        for x, y in scatter(shape, max(1, round(shape.area / 200)), rng):
            add(x, y, rng.uniform(4, 9), "round", start + int(rng.integers(5, 60)), place.NOW)
    for grove in geography["orchards"]:
        for x, y in scatter(place.area(grove["area"]), grove["count"], rng):
            add(x, y, rng.uniform(4, 8), "round", place.year(grove["from"]) + int(rng.integers(0, 60)), place.year(grove["to"]) + int(rng.integers(-30, 40)))
    for bank in banks:
        for at in np.cumsum(rng.uniform(0.3, 1.7, int(bank.length / WILLOWS)) * WILLOWS):
            p = bank.interpolate(float(at))
            x, y = p.x + rng.normal(0, 7), p.y + rng.normal(0, 7)
            if rng.random() < 0.7:
                start = int(rng.integers(500, 1900))
                add(x, y, rng.uniform(7, 14), "round", start, place.NOW if start > 1700 else start + int(rng.integers(250, 900)))
    trees.country(2600, DANISH)
    return trees.all(), woods.stands()
