"""Trees of Cologne: the forest that the first farmers cleared, today's parks, woods and avenues, and the vineyards,
gardens and orchards behind the wall of 1180."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import DANISH, Planting, Woods, scatter

# Beech, oak and lime are drawn round. Spruce came with the foresters of the 19th century.
WOOD = {"round": 0.9, "birch": 0.1}
# The parks and woods are large, so their trees stand further apart than the shared density, which keeps the tiles small.
SPARSER = 1.7


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list) -> tuple[np.ndarray, np.ndarray]:
    """Single trees, and stands of trees in the woods."""
    trees, woods = Planting(water, buildings, seed=1833), Woods(spacing=95)
    rng, add = trees.rng, trees.add
    trees.parks([(shape, dense * SPARSER) for shape, dense in green], DANISH)
    for wood in geography["forests"]:
        woods.close(trees, place.area(wood["area"]), WOOD, place.year(wood["from"]), place.year(wood["to"]))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 16), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    # Fruit trees in the yards inside the blocks.
    for shape, start in yards:
        middle = shape.representative_point()
        spread = 220 if np.hypot(middle.x, middle.y) > 2200 else 170
        for x, y in scatter(shape, max(1, round(shape.area / spread)), rng):
            add(x, y, rng.uniform(4, 10), "round", start + int(rng.integers(5, 60)), place.NOW)
    # Orchards and gardens behind the wall of 1180, until the city filled the ground inside it.
    for grove in geography["orchards"]:
        for x, y in scatter(place.area(grove["area"]), grove["count"], rng):
            add(x, y, rng.uniform(4, 9), "round", place.year(grove["from"]) + int(rng.integers(0, 80)), place.year(grove["to"]) + int(rng.integers(-30, 40)))
    trees.country(2600, DANISH)
    return trees.all(), woods.stands()
