"""Trees of York: today's parks and streets, the Forest of Galtres north of the city, the woods before the fields, and
the gardens and orchards behind the houses."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Oak, ash, lime and alder are drawn round. Birch grew on the sandy heaths of the vale.
VALE = {"round": 0.9, "birch": 0.08, "scots": 0.02}
# Square metres for each tree of a wood, unless it says so itself, and for each fruit tree in a yard.
WOOD, FRUIT = 3200, 260


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list) -> np.ndarray:
    trees = Planting(water, buildings, seed=735)
    rng, add = trees.rng, trees.add
    trees.parks(green, VALE)
    for wood in geography["forests"]:
        shape, first, last = place.area(wood["area"]), place.year(wood["from"]), place.year(wood["to"])
        for x, y in scatter(shape, int(shape.area / wood.get("spread", WOOD)), rng):
            kind = rng.choice(list(VALE), p=list(VALE.values()))
            add(x, y, rng.uniform(10, 20), str(kind), first + int(rng.integers(0, 30)), min(last + int(rng.integers(-60, 60)), place.NOW))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 240)), rng):
            add(x, y, rng.uniform(5, 13), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    for shape, start in yards:
        for x, y in scatter(shape, round(shape.area / FRUIT), rng):
            add(x, y, rng.uniform(4, 9), "round", start + int(rng.integers(5, 40)), place.NOW)
    for count, (from_, to), (until, last) in ((700, (120, 300), (450, 700)), (2200, (1150, 1300), (1560, 1800)), (1800, (1660, 1780), (1840, 1910))):
        for x, y in scatter(place.area(geography["orchards"]), count, rng):
            add(x, y, rng.uniform(4, 9), "round", int(rng.integers(from_, to)), int(rng.integers(until, last)))
    trees.country(5000, VALE)
    return trees.all()
