"""Trees round Pompeii: the vines and olives of the farms before 79, the woods of the mountain, the royal parks, and the
pines and orchards of today. Their places are drawn by chance. The eruption of 79 leaves no tree of the country round the
volcano, and those after it come back within a few centuries."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.trees import Planting, scatter

COUNTRY = {"round": 0.55, "olive": 0.25, "pine": 0.12, "cypress": 0.08}
PARKS = {"round": 0.45, "pine": 0.4, "palm": 0.05, "cypress": 0.05, "olive": 0.05}
WOODS = {"round": 0.8, "pine": 0.17, "cypress": 0.03}
VINES = {"round": 1.0}
HEIGHTS = {"olive": (3.5, 6.5), "pine": (8, 16), "cypress": (8, 15), "round": (6, 14), "palm": (6, 12)}
ERUPTION = 79
# When trees grew again on the ash.
BACK = (110, 420)


class Vesuvian(Planting):
    """No tree outlives 79, except in the hills of the south, and none stands on land before it was land."""

    def __init__(self, water, buildings: list[Building], shores: Shores, spared: shapely.Geometry, seed: int = 79):
        super().__init__(water, buildings, seed=seed)
        self.shores, self.spared = shores, spared
        shapely.prepare(spared)

    def add(self, x: float, y: float, height: float, kind: str, start: int, end: int) -> None:
        at = shapely.Point(x, y)
        if won := self.shores.land_since(at):
            start = max(start, won + int(self.rng.integers(3, 25)))
        spans = [(start, end)]
        if start < ERUPTION < end and not self.spared.contains(at):
            spans = [(start, ERUPTION), (int(self.rng.integers(*BACK)), end)]
        for first, last in spans:
            if last - first > 10:
                super().add(x, y, height, kind, first, last)


def plant(green: list, avenues: list, geography: dict, water, shores: Shores, buildings: list[Building]) -> np.ndarray:
    # The hills of Lettere, Gragnano and Faito, which the ash fell on more thinly.
    spared = shapely.box(-place.HALF, -place.HALF, place.HALF, -8_300)
    trees = Vesuvian(water, buildings, shores, spared)
    rng = trees.rng
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"]).difference(water)
        first, last = place.year(garden["from"]), place.year(garden["to"])
        kinds = WOODS if garden.get("wood") else VINES if last == ERUPTION else PARKS
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            height = rng.uniform(2, 4) if kinds is VINES else rng.uniform(*HEIGHTS[kind])
            grown = last if last in (ERUPTION, place.NOW) else last + int(rng.integers(0, 6))
            trees.add(x, y, height, kind, first + (int(rng.integers(0, 30)) if first > -900 else 0), grown)
    trees.country(3600, COUNTRY)
    return trees.all()
