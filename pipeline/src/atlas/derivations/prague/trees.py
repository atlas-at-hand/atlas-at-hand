"""Trees of Prague: the woods of Šárka, Krč, Kunratice and the valleys, the gardens of the castle, the palaces and the
monasteries, the orchards of Petřín, today's parks and the avenues."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

NORTHERN = {"round": 0.85, "pine": 0.15}


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1620)
    rng, add = trees.rng, trees.add
    young = []
    gardens = [(place.area(g["area"]), place.year(g["from"]), place.year(g["to"]), g.get("spread", 260)) for g in geography["gardens"]]
    for shape, _, _, _ in gardens:
        shapely.prepare(shape)
    for shape, dense in green:
        # Woods away from the towns are old: they stood before the city and still stand.
        far = float(np.hypot(*shape.centroid.coords[0])) > 2500
        if dense <= 230 and far and shape.area > 20_000:
            for x, y in scatter(shape, int(shape.area / (dense * 1.5)), rng):
                kind = "pine" if rng.random() < 0.2 else "round"
                add(x, y, rng.uniform(12, 22), kind, place.here().first - 100, place.NOW)
        else:
            young.append((shape, dense))
    trees.parks(young, NORTHERN)
    trees.avenues(avenues)
    for shape, first, last, spread in gardens:
        for x, y in scatter(shape, int(shape.area / spread), rng):
            add(x, y, rng.uniform(6, 15), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    trees.country(5000, NORTHERN)
    return trees.all()
