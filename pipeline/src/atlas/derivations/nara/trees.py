"""Trees of Nara: the primeval forest of Mount Kasuga, the woods of the hills, the groves of the temples and shrines,
the trees of Nara Park, and those of the country between the fields."""

from __future__ import annotations

import numpy as np
import shapely
import shapely.prepared

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Round ones are oaks, chinquapins and camphors, pines red pines, cypresses the cedars and cypresses of the hills.
HILLS = {"round": 0.6, "pine": 0.22, "cypress": 0.18}
GARDENS = {"round": 0.6, "pine": 0.3, "cypress": 0.1}
COUNTRY = {"round": 0.7, "pine": 0.2, "cypress": 0.1}
# Far from the middle the woods get fewer trees, to keep the files small.
THIN = ((4000, 1.6), (7000, 3.0), (10000, 5.0))
# Green land larger than this, in square metres, outside the towns of today is wood that stood before the city.
WOOD = 20_000
# Metres over which an old wood thins out into the ground of a town or park.
EDGE = 120.0


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building], plan: shapely.Geometry) -> np.ndarray:
    """`plan` is the ground of Heijō-kyō, whose woods of today are parks and gardens of our time, not old woods. So are
    those of the old town, of Nara Park and of the precincts, whose own trees come from the gardens."""
    trees = Planting(water, buildings, seed=710)
    rng = trees.rng
    towns = shapely.union_all([plan, *(place.area(a) for a in geography["later"][0]["areas"]), *(place.area(g["area"]) for g in geography["gardens"])])
    for shape, dense in green:
        away = float(np.hypot(*shape.centroid.coords[0]))
        dense = dense * 1.5 * max([1.0, *(factor for far, factor in THIN if away > far)])
        old = shape.difference(towns) if shape.area > WOOD else shapely.Polygon()
        for part, start in ((old, place.here().first), (shape.difference(old), 1890)):
            if part.is_empty or part.area < 1:
                continue
            points = scatter(part, int(part.area / (dense if away < 6000 else dense * 2.2)), rng)
            if start > place.here().first and not old.is_empty:
                # The old wood thins out into the town's ground over a few hundred metres, not at a straight line.
                away_from_wood = shapely.distance(old, shapely.points(points)) if len(points) else np.zeros(0)
                starts = np.where(rng.random(len(points)) < np.exp(-away_from_wood / EDGE), place.here().first, start)
            else:
                starts = np.full(len(points), start)
            for (x, y), first in zip(points, starts, strict=True):
                kind = rng.choice(list(HILLS), p=list(HILLS.values()))
                trees.add(x, y, rng.uniform(13, 24) if kind == "pine" else rng.uniform(9, 18), kind, int(first), place.NOW)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(GARDENS), p=list(GARDENS.values()))
            trees.add(x, y, rng.uniform(10, 22) if kind != "round" else rng.uniform(8, 16), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW))
    trees.country(1600, COUNTRY)
    return trees.all()
