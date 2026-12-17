"""Trees of St Petersburg: today's parks, woods and avenues, the forest and bog before the city, and its gardens.

No tree stands where the water of its time was: each starts once its ground is land.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.st_petersburg.waters import Dry

# Birch, alder, lime and willow are drawn round, and spruce and pine as narrow cones and pines.
NORTHERN = {"round": 0.7, "cypress": 0.14, "pine": 0.16}


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list, dry: Dry) -> np.ndarray:
    trees = Planting(water, buildings, seed=1703)
    rng, add = trees.rng, trees.add
    trees.parks(green, NORTHERN)
    for wood in geography["forests"]:
        shape, last = place.area(wood["area"]), place.year(wood["to"])
        # Bog and wet ground between the trees: thinner than a forest on dry ground.
        for x, y in scatter(shape, int(shape.area / 2400), rng):
            kind = rng.choice(list(NORTHERN), p=list(NORTHERN.values()))
            add(x, y, rng.uniform(9, 22), str(kind), -1100, last + int(rng.integers(-40, 90)))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 18), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    # Limes, birches and poplars in the yards inside the blocks, fewer in the crowded middle.
    for shape, start in yards:
        middle = shape.representative_point()
        spread = 140 if np.hypot(middle.x, middle.y) > 3000 else 260
        for x, y in scatter(shape, max(1, round(shape.area / spread)), rng):
            add(x, y, rng.uniform(5, 13), "round", start + int(rng.integers(5, 30)), place.NOW)
    trees.country(5000, NORTHERN)
    return on_land(trees.all(), dry)


def on_land(planted: np.ndarray, dry: Dry) -> np.ndarray:
    """A tree on ground that was water in its years starts once the ground is land, or is left out. The columns are
    x, y, height, kind, start and end."""
    if not len(planted):
        return planted
    since = dry.many(planted[:, :2])
    planted[:, 4] = np.maximum(planted[:, 4], since + 8)
    return planted[planted[:, 5] - planted[:, 4] >= 5]
