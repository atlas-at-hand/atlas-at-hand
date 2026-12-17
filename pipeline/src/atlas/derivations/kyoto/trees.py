"""Trees of Kyoto: the woods of the hills, of pine, cedar and leafy trees, the groves of the shrines, and the bamboo on the Odoi."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Round ones are maples, oaks and camphors. Pines are red pines, cypresses stand for the cedars and cypresses of the hills.
HILLS = {"round": 0.55, "pine": 0.25, "cypress": 0.2}
GARDENS = {"round": 0.6, "pine": 0.3, "cypress": 0.1}
COUNTRY = {"round": 0.7, "pine": 0.2, "cypress": 0.1}
# The woods of the hills cover much of the ground. Far from the middle they get fewer trees, to keep the files small.
THIN = ((4000, 1.6), (7000, 3.0), (10000, 5.0))


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=794)
    rng = trees.rng
    thinned = []
    for shape, dense in green:
        away = float(np.hypot(*shape.centroid.coords[0]))
        thinned.append((shape, dense * 1.5 * max([1.0, *(factor for far, factor in THIN if away > far)])))
    trees.parks(thinned, HILLS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(GARDENS), p=list(GARDENS.values()))
            trees.add(x, y, rng.uniform(10, 20) if kind != "round" else rng.uniform(7, 14), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW))
    # Bamboo was planted on the earthwork to hold it; round crowns stand for it.
    for wall in geography["walls"]:
        if wall["surface"] != "mound" or "points" not in wall:
            continue
        line = place.line(wall["points"])
        for at in np.arange(0, line.length, 9.0):
            p = line.interpolate(at)
            for side in (-1, 1):
                trees.add(p.x + rng.normal(0, 2) + side * 2.5, p.y + rng.normal(0, 2), rng.uniform(7, 11), "round",
                          place.year(wall["from"]) + int(rng.integers(5, 20)), place.year(wall["to"]))
    trees.country(1600, COUNTRY)
    return trees.all()
