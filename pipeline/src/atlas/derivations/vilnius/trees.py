"""Trees of Vilnius: the pine forests on the hills around the valley, today's parks, the gardens of the monasteries and
palaces, the orchards in the yards of the timber suburbs, and the avenues."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Oak, lime, birch and maple are drawn round, pine and spruce as cones. Pine forests cover the hills around Vilnius.
NORTHERN = {"round": 0.6, "pine": 0.4}


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list) -> np.ndarray:
    trees = Planting(water, buildings, seed=1323)
    rng, add = trees.rng, trees.add
    young = []
    for shape, dense in green:
        # Woods away from the town are old: they stood before the city and still stand.
        far = float(np.hypot(*shape.centroid.coords[0])) > 2500
        if dense <= 230 and far and shape.area > 20_000:
            for x, y in scatter(shape, int(shape.area / (dense * 1.5)), rng):
                add(x, y, rng.uniform(12, 24), "pine" if rng.random() < 0.6 else "round", place.here().first - 100, place.NOW)
        else:
            young.append((shape, dense))
    trees.parks(young, NORTHERN)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(6, 15), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    # Fruit trees and limes in the yards and gardens behind the houses, more of them away from the middle.
    for shape, start in yards:
        middle = shape.representative_point()
        spread = 110 if np.hypot(middle.x, middle.y) > 2000 else 170
        for x, y in scatter(shape, max(1, round(shape.area / spread)), rng):
            add(x, y, rng.uniform(5, 12), "round", start + int(rng.integers(5, 30)), place.NOW)
    trees.country(5000, NORTHERN)
    return trees.all()
