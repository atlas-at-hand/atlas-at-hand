"""Trees of Lisbon: today's parks and avenues, the gardens of palaces and convents, the forest planted on Monsanto from
1934, and the olives, pines and orchards of the country around the city. Their places are drawn by chance."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.trees import Planting, scatter

# Olives, stone pines, cypresses and broad trees such as cork oaks and planes.
COUNTRY = {"round": 0.5, "olive": 0.28, "pine": 0.16, "cypress": 0.06}
PARKS = {"round": 0.5, "pine": 0.3, "cypress": 0.08, "palm": 0.04, "olive": 0.08}
HEIGHTS = {"olive": (3.5, 6.5), "pine": (8, 15), "cypress": (8, 16), "round": (6, 14), "palm": (6, 12)}


class Lisbon(Planting):
    """No tree stands on land won from the river before it was land."""

    def __init__(self, water, buildings: list[Building], shores: Shores, seed: int = 1934):
        super().__init__(water, buildings, seed=seed)
        self.shores = shores

    def add(self, x: float, y: float, height: float, kind: str, start: int, end: int) -> None:
        if won := self.shores.land_since(shapely.Point(x, y)):
            start = max(start, won + int(self.rng.integers(3, 25)))
        if end - start > 10:
            super().add(x, y, height, kind, start, end)


def plant(green: list, avenues: list, geography: dict, water, shores: Shores, buildings: list[Building]) -> np.ndarray:
    trees = Lisbon(water, buildings, shores)
    rng, add = trees.rng, trees.add
    # Monsanto was bare hills with windmills and fields until the city planted its forest from 1934.
    forest = prep(place.area(geography["monsanto"]))
    later = [(shape, dense) for shape, dense in green if forest.contains(shape.representative_point())]
    trees.parks([g for g in green if g not in later], PARKS)
    for shape, dense in later:
        for x, y in scatter(shape, int(shape.area / (dense * 2.2)), rng):
            kind = rng.choice(["pine", "round", "cypress"], p=[0.55, 0.35, 0.1])
            add(x, y, rng.uniform(*HEIGHTS[kind]), str(kind), int(rng.integers(1936, 1965)), place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            add(x, y, rng.uniform(*HEIGHTS[kind]), str(kind), first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 6)), place.NOW))
    trees.country(3200, COUNTRY)
    return trees.all()
