"""Trees of St Petersburg: today's parks, woods and avenues, the forest and bog before the city, and its gardens.

No tree stands where the water of its time was: each starts once its ground is land.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import WOODS, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods, scatter
from atlas.derivations.st_petersburg.waters import Dry

# Birch, alder, lime and willow are drawn round, and spruce and pine as narrow cones and pines.
NORTHERN = {"round": 0.7, "cypress": 0.14, "pine": 0.16}


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list, dry: Dry,
          kinds: dict[str, float] = NORTHERN, woods: Woods | None = None) -> np.ndarray:
    """The single trees. With `woods`, the `forests` and today's woods are closed woods in it instead (city/trees.py)."""
    trees = Planting(water, buildings, seed=1703)
    rng, add = trees.rng, trees.add
    if woods:
        # Today's woods, but not where a forest of the content still stands, which would hold them twice.
        lasting = shapely.union_all([place.area(w["area"]) for w in geography["forests"] if place.year(w["to"]) >= place.NOW])
        trees.parks([g for g in green if g[1] > WOODS["forest"]], kinds)
        for shape, dense in green:
            if dense <= WOODS["forest"] and not (wild := shape.difference(lasting)).is_empty:
                woods.close(trees, wild, kinds, 1890, place.NOW)
    else:
        trees.parks(green, kinds)
    for wood in geography["forests"]:
        shape, last = place.area(wood["area"]), place.year(wood["to"])
        if woods:
            woods.close(trees, shape, kinds, -1100, last)
            continue
        # Bog and wet ground between the trees: thinner than a forest on dry ground.
        for x, y in scatter(shape, int(shape.area / 2400), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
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
    trees.country(5000, kinds)
    if woods:
        woods.rows = [tuple(row) for row in on_land(woods.stands(), dry, years=6)]
    return on_land(trees.all(), dry)


def on_land(planted: np.ndarray, dry: Dry, years: int = 4) -> np.ndarray:
    """A tree on ground that was water in its years starts once the ground is land, or is left out. The columns are
    x, y and the others, with start and end at `years` (4 for trees, 6 for stands)."""
    if not len(planted):
        return planted
    since = dry.many(planted[:, :2])
    planted[:, years] = np.maximum(planted[:, years], since + 8)
    return planted[planted[:, years + 1] - planted[:, years] >= 5]
