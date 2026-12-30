"""Trees of Lyon: the woods of the hills and the willows of the Rhône's islands, today's parks, woods and avenues, and the
vines, gardens and orchards of the convents that covered the slopes until the 19th century."""

from __future__ import annotations

import numpy as np
import shapely
import shapely.affinity

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import DANISH, Planting, Woods, scatter

# Oak, chestnut, plane, ash, willow and poplar are all drawn round.
WOOD = {"round": 1.0}
# The parks and woods are large, so their trees stand further apart than the shared density, which keeps the tiles small.
SPARSER = 2.0


def ragged(shape: shapely.Geometry, rng: np.random.Generator) -> shapely.Geometry:
    """A wood with an uneven edge and glades, instead of the straight lines it was written down with."""
    west, south, east, north = shape.bounds
    around = shape.boundary
    tufts = [around.interpolate(d).buffer(rng.uniform(25, 90), quad_segs=3) for d in np.arange(0, around.length, 70)]
    keep = [t for t in tufts if rng.random() < 0.5]
    cut = [t for t in tufts if rng.random() < 0.35]
    glades = [shapely.affinity.scale(shapely.Point(rng.uniform(west, east), rng.uniform(south, north)).buffer(rng.uniform(25, 90), quad_segs=3), 1, rng.uniform(0.4, 1))
              for _ in range(int((east - west) * (north - south) / 160_000))]
    return shapely.union_all([shape, *keep]).difference(shapely.union_all([*cut, *glades]))


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], yards: list) -> tuple[np.ndarray, np.ndarray]:
    """Single trees, and stands of trees in the woods."""
    trees, woods = Planting(water, buildings, seed=1857), Woods(spacing=70)
    rng, add = trees.rng, trees.add
    trees.parks([(shape, dense * SPARSER) for shape, dense in green], DANISH)
    cleared = shapely.union_all([place.area(e["area"]) for e in geography["early"]])
    for wood in geography["forests"]:
        woods.close(trees, ragged(place.area(wood["area"]).difference(cleared), rng), WOOD, place.year(wood["from"]), place.year(wood["to"]))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            add(x, y, rng.uniform(7, 16), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 20)), place.NOW))
    # Fruit trees in the yards inside the blocks.
    for shape, start in yards:
        middle = shape.representative_point()
        for x, y in scatter(shape, round(shape.area / (320 if np.hypot(middle.x, middle.y) > 2200 else 260)), rng):
            add(x, y, rng.uniform(4, 10), "round", start + int(rng.integers(5, 60)), place.NOW)
    for grove in geography["orchards"]:
        for x, y in scatter(place.area(grove["area"]), grove["count"], rng):
            add(x, y, rng.uniform(2.5, 7), "round", place.year(grove["from"]) + int(rng.integers(0, 80)), place.year(grove["to"]) + int(rng.integers(-30, 40)))
    trees.country(2600, DANISH)
    return trees.all(), woods.stands()
