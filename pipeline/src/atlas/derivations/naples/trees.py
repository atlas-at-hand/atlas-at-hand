"""Trees of Naples: today's parks and avenues, the royal woods of Capodimonte and Astroni, the gardens of villas and
convents, the pines of Posillipo and the vines, olives and orchards of the country around the city. Their places are
drawn by chance."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.trees import Planting, scatter

# Olives, stone pines, cypresses and broad trees such as holm oaks, chestnuts and fruit trees.
COUNTRY = {"round": 0.55, "olive": 0.2, "pine": 0.18, "cypress": 0.07}
PARKS = {"round": 0.5, "pine": 0.28, "palm": 0.08, "cypress": 0.06, "olive": 0.08}
WOODS = {"round": 0.8, "pine": 0.15, "cypress": 0.05}
HEIGHTS = {"olive": (3.5, 6.5), "pine": (9, 18), "cypress": (8, 16), "round": (6, 15), "palm": (6, 13)}


class Naples(Planting):
    """No tree stands on land won from the sea before it was land."""

    def __init__(self, water, buildings: list[Building], shores: Shores, seed: int = 1735):
        super().__init__(water, buildings, seed=seed)
        self.shores = shores

    def add(self, x: float, y: float, height: float, kind: str, start: int, end: int) -> None:
        if won := self.shores.land_since(shapely.Point(x, y)):
            start = max(start, won + int(self.rng.integers(3, 25)))
        if end - start > 10:
            super().add(x, y, height, kind, start, end)


def plant(green: list, avenues: list, geography: dict, water, shores: Shores, buildings: list[Building]) -> np.ndarray:
    trees = Naples(water, buildings, shores)
    rng, add = trees.rng, trees.add
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        kinds = WOODS if garden.get("wood") else PARKS
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            add(x, y, rng.uniform(*HEIGHTS[kind]), str(kind), first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 6)), place.NOW))
    trees.country(3000, COUNTRY)
    return trees.all()
