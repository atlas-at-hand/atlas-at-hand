"""Trees of Kyoto: the woods of the hills, of pine, cedar and leafy trees, the groves of the shrines, and the bamboo on the Odoi."""

from __future__ import annotations

import numpy as np
import shapely
import shapely.prepared

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Round ones are maples, oaks and camphors. Pines are red pines, cypresses stand for the cedars and cypresses of the hills.
HILLS = {"round": 0.55, "pine": 0.25, "cypress": 0.2}
GARDENS = {"round": 0.6, "pine": 0.3, "cypress": 0.1}
COUNTRY = {"round": 0.7, "pine": 0.2, "cypress": 0.1}
# The woods of the hills cover much of the ground. Far from the middle they get fewer trees, to keep the files small.
THIN = ((4000, 1.6), (7000, 3.0), (10000, 5.0))
# Green land larger than this, in square metres, outside the old city is wood that stood before the city.
WOOD = 20_000


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=794)
    rng = trees.rng
    old_town = shapely.prepared.prep(place.area(geography["later"][0]["areas"][0]))
    thinned = []
    for shape, dense in green:
        away = float(np.hypot(*shape.centroid.coords[0]))
        thinned.append((shape, dense * 1.5 * max([1.0, *(factor for far, factor in THIN if away > far)])))
    # The woods of the hills are old, the parks of the city new.
    for shape, dense in thinned:
        start = place.here().first if shape.area > WOOD and not old_town.intersects(shape) else 1890
        near = float(np.hypot(*shape.centroid.coords[0])) < 6000
        for x, y in scatter(shape, int(shape.area / (dense if near else dense * 2.2)), rng):
            kind = rng.choice(list(HILLS), p=list(HILLS.values()))
            trees.add(x, y, rng.uniform(13, 22) if kind == "pine" else rng.uniform(8, 16), kind, start, place.NOW)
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
