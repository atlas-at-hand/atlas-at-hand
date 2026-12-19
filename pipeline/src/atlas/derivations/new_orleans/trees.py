"""The trees of New Orleans: live oaks in the parks and along the avenues, trees in the yards, and the cypress swamp.

Behind the natural levee of the river the ground falls to the back swamp, which was cypress and tupelo forest until the
town's pumps drained it from the 1890s. Here every place that lies low today holds swamp trees until the town reaches it
or, where it did not, until the drainage or logging of its part of the city, estimated. The swamps of New Orleans East
lasted into the 1960s.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

TREES = {"round": 0.85, "palm": 0.1, "pine": 0.05}
SWAMP = {"round": 0.6, "cypress": 0.4}
# Square metres per swamp tree, and the height of today's ground below which the swamp lay, in metres.
SWAMP_SPREAD, SWAMP_BELOW = 3000, 0.8
# East of this many metres from the middle the swamp lasted longer.
EAST = 5500


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list, heights: ground.Ground, growth) -> np.ndarray:
    trees = Planting(water, buildings, seed=1718)
    rng, add = trees.rng, trees.add
    trees.parks(green, TREES)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 14), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    # Oaks, magnolias and fruit trees in the yards.
    for shape, start in yards:
        middle = shape.representative_point()
        spread = 400 if np.hypot(middle.x, middle.y) > 2500 else 320
        for x, y in scatter(shape, max(1, round(shape.area / spread)), rng):
            add(x, y, rng.uniform(6, 13), "round" if rng.random() < 0.9 else "palm", start + int(rng.integers(5, 30)), place.NOW)
    for x, y in scatter(place.area(geography["orchards"]), 4000, rng):
        add(x, y, rng.uniform(5, 10), "round", int(rng.integers(1730, 1790)), int(rng.integers(1830, 1880)))
    swamp(trees, heights, growth)
    return trees.all()


def swamp(trees: Planting, heights: ground.Ground, growth) -> None:
    """Cypress and tupelo on the low ground, until the town or the drainage took it."""
    rng = trees.rng
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    town = prep(growth.by(place.NOW))
    spots = np.array(list(scatter(window, int(window.area / SWAMP_SPREAD), rng)))
    for (x, y), z in zip(spots.tolist(), heights.at(spots[:, 0], spots[:, 1]).tolist(), strict=True):
        if z > SWAMP_BELOW or rng.random() < np.clip((z + 0.3) / (SWAMP_BELOW + 0.3), 0, 1) * 0.6:
            continue
        at = shapely.Point(x, y)
        reached = growth.year(at)
        if reached is not None:
            end = reached + int(rng.integers(-15, 5))
        elif x > EAST and y > -2000:
            end = int(rng.integers(1955, 1975))
        elif town.contains(at):
            end = int(rng.integers(1895, 1925))
        else:
            end = int(rng.integers(1900, 1940)) if rng.random() < 0.8 else place.NOW
        kind = rng.choice(list(SWAMP), p=list(SWAMP.values()))
        trees.add(x, y, rng.uniform(14, 26), str(kind), -2000, end)
