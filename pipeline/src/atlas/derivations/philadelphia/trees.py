"""Trees of Philadelphia: today's parks and the woods of the Wissahickon, the squares and gardens, the trees along the
Parkway, and the closed forest that Penn's surveyors laid the streets through."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods, scatter

# Oaks, chestnuts, hickories and tulip trees, with pines on the sands across the river.
EASTERN = {"round": 0.92, "pine": 0.08}
# Square metres per tree in the forest. A stand of it is one row of the tile for 16 trees.
SPACING = 260.0


def plant(green: list, avenues: list, geography: dict, water: BaseGeometry, buildings: list[Building]) -> tuple[np.ndarray, np.ndarray]:
    """The trees that stand alone, and the stands of the forest."""
    trees, woods = Planting(water, buildings, seed=1682), Woods(SPACING)
    rng = trees.rng
    trees.parks(green, EASTERN)
    open_ = shapely.union_all([place.area(a) for a in geography["clearings"]])
    for wood in geography["forests"]:
        for shape in place.polygons(place.area(wood["area"]).difference(open_)):
            woods.close(trees, shape, EASTERN, place.year(wood["from"]), place.year(wood["to"]), height=(17, 29))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        low, high = garden.get("heights", [7, 16])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            trees.add(x, y, rng.uniform(low, high), "round", first + int(rng.integers(0, 15)), min(last + int(rng.integers(0, 20)), place.NOW))
    trees.country(5000, EASTERN)
    return trees.all(), woods.stands()
