"""Trees of Marseille: Aleppo pines and oaks on the hills, today's parks and avenues of planes, and the vines, olives and
gardens that lay around the town until the 19th century."""

from __future__ import annotations

import numpy as np
import shapely
import shapely.affinity

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods, scatter

# Aleppo pines are drawn as pines, and evergreen oaks and planes round.
WOOD = {"pine": 0.75, "round": 0.25}
PARK = {"round": 0.55, "pine": 0.33, "cypress": 0.07, "olive": 0.03, "palm 1850": 0.02}
COUNTRY = {"round": 0.3, "pine": 0.38, "olive": 0.24, "cypress": 0.08}
# The woods and parks are large, so their trees stand further apart than the shared density, which keeps the tiles small.
SPARSER = 2.4


def ragged(shape: shapely.Geometry, rng: np.random.Generator) -> shapely.Geometry:
    """A wood with an uneven edge and glades of bare rock, instead of the straight lines it was written down with."""
    west, south, east, north = shape.bounds
    around = shape.boundary
    tufts = [around.interpolate(d).buffer(rng.uniform(25, 90), quad_segs=3) for d in np.arange(0, around.length, 70)]
    keep = [t for t in tufts if rng.random() < 0.5]
    cut = [t for t in tufts if rng.random() < 0.35]
    glades = [shapely.affinity.scale(shapely.Point(rng.uniform(west, east), rng.uniform(south, north)).buffer(rng.uniform(30, 120), quad_segs=3), 1, rng.uniform(0.4, 1))
              for _ in range(int((east - west) * (north - south) / 90_000))]
    return shapely.union_all([shape, *keep]).difference(shapely.union_all([*cut, *glades]))


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list) -> tuple[np.ndarray, np.ndarray]:
    """Single trees, and stands of trees in the woods."""
    trees, woods = Planting(water, buildings, seed=1720), Woods(spacing=95)
    rng, add = trees.rng, trees.add
    trees.parks([(shape, dense * SPARSER) for shape, dense in green], PARK)
    cleared = shapely.union_all([place.area(e["area"]) for e in geography["early"]])
    for wood in geography["forests"]:
        woods.close(trees, ragged(place.area(wood["area"]).difference(cleared), rng), WOOD, place.year(wood["from"]), place.year(wood["to"]))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            kind = rng.choice(["olive", "round", "cypress"], p=[0.5, 0.4, 0.1])
            add(x, y, rng.uniform(3, 6) if kind == "olive" else rng.uniform(5, 11), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 20)), place.NOW))
    # Planes and fruit trees in the yards inside the blocks.
    for shape, start in yards:
        middle = shape.representative_point()
        for x, y in scatter(shape, round(shape.area / (340 if np.hypot(middle.x, middle.y) > 2200 else 280)), rng):
            add(x, y, rng.uniform(4, 10), "round", start + int(rng.integers(5, 60)), place.NOW)
    for grove in geography["orchards"]:
        for x, y in scatter(place.area(grove["area"]), grove["count"], rng):
            add(x, y, rng.uniform(2.5, 6), "olive" if rng.random() < 0.7 else "round", place.year(grove["from"]) + int(rng.integers(0, 80)), place.year(grove["to"]) + int(rng.integers(-30, 40)))
    trees.country(2600, COUNTRY)
    return trees.all(), woods.stands()
