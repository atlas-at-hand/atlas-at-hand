"""Trees of London: today's parks and streets, the old woods, the gardens and squares, and the orchards around the town."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

NORTHERN = {"round": 0.96, "pine": 0.04}


def plant(green: list, avenues: list, geography: dict, river: shapely.Geometry, buildings: list[Building]) -> np.ndarray:
    trees = Planting(river, buildings, seed=1666)
    rng, add = trees.rng, trees.add
    trees.parks(green, NORTHERN)
    for wood in geography["forests"]:
        shape, last = place.area(wood["area"]), place.year(wood["to"])
        for x, y in scatter(shape, int(shape.area / 2600), rng):
            add(x, y, rng.uniform(10, 20), "round", -1100, last + int(rng.integers(0, 250)))
    trees.avenues(avenues)
    _gardens(trees, geography["gardens"])
    for count, (from_, to), (until, last) in ((2_500, (-100, 300), (600, 1050)), (5_000, (1000, 1250), (1600, 1800))):
        for x, y in scatter(place.area(geography["orchards"]["area"]), count, rng):
            add(x, y, rng.uniform(4, 10), "round", int(rng.integers(from_, to)), int(rng.integers(until, last)))
    trees.country(7000, NORTHERN)
    return trees.all()


def gardens(entries: list[dict], river: shapely.Geometry, buildings: list[Building]) -> np.ndarray:
    """The trees of the gardens alone, for gardens added to a city that is there already (amend.py)."""
    trees = Planting(river, buildings, seed=1666)
    _gardens(trees, entries)
    return trees.all()


def _gardens(trees: Planting, entries: list[dict]) -> None:
    rng = trees.rng
    for garden in entries:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            trees.add(x, y, rng.uniform(7, 16), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
