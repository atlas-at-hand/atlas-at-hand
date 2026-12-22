"""Trees of the valley of Oaxaca: oaks and pines on the high slopes of San Felipe, which are a national park today, dry
woods on the lower hills, which people cut and cleared as they moved onto them, trees along the rivers, the gardens of
the convents and today's parks. All of it but the parks is an estimate."""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods, scatter

# Closed woods grow above this height, in metres over the sea, and single trees below it.
WOODED = 1960.0
WOODS = {"round": 0.6, "pine": 0.4}
PARKS = {"round": 0.86, "palm": 0.08, "cypress": 0.06}


def high(heights, above: float, cell: float = 40.0) -> BaseGeometry:
    """The land over a height."""
    n = int(2 * place.HALF / cell)
    at = (np.arange(n) + 0.5) * cell - place.HALF
    x, y = np.meshgrid(at, -at)
    grid = (heights.at(x.ravel(), y.ravel()).reshape(n, n) > above).astype(np.uint8)
    found = [shapely.geometry.shape(s) for s, value in shapes(grid, transform=Affine(cell, 0, -place.HALF, 0, -cell, place.HALF)) if value == 1]
    return shapely.union_all([s.simplify(cell) for s in found if s.area > 60_000]).buffer(0)


def plant(green: list, geography: dict, water: BaseGeometry, buildings: list[Building], heights) -> tuple[np.ndarray, np.ndarray]:
    trees, woods = Planting(water, buildings, seed=1400), Woods(95.0)
    rng = trees.rng
    trees.parks([(shape, max(dense, 260)) for shape, dense in green], PARKS)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            trees.add(x, y, rng.uniform(6, 13), "round", first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 20)), place.NOW))
    for part in shapely.get_parts(high(heights, WOODED)):
        woods.close(trees, part, WOODS, place.here().first - 100, place.NOW + 200, height=(8, 16))
    country(trees, heights, water)
    return trees.all(), woods.stands()


def country(trees: Planting, heights, water: BaseGeometry, count: int = 5200) -> None:
    """Groups of trees on the hills and along the rivers. Half of them fell in the first thousand years of the city, for its
    houses, its fields and its plaster, and most of the others grew again when it was empty."""
    rng = trees.rng
    spots = rng.uniform(-place.HALF, place.HALF, (count, 2))
    ground = heights.at(spots[:, 0], spots[:, 1])
    near = shapely.distance(water, shapely.points(spots)) < 120
    for (x, y), z, wet in zip(spots, ground, near, strict=True):
        if z > WOODED or (z < 1640 and not wet and rng.random() < 0.5):
            continue
        hill = z > 1660
        for dx, dy in rng.normal(0, 40, (int(rng.integers(4, 13)), 2)):
            tall = rng.uniform(8, 15) if wet else rng.uniform(3.5, 7.5)
            if hill:
                first = int(rng.integers(-500, 200))
                spells = [(-1500, first), (int(rng.integers(900, 1250)), int(rng.integers(1700, 2050)))]
            else:
                spells = [(-1500, int(rng.integers(-1000, 300)))] if rng.random() < 0.5 else [(int(rng.integers(-1400, 1500)), int(rng.integers(1880, 2050)))]
            for start, end in spells:
                trees.add(x + dx, y + dy, tall, "round", start, min(end, place.NOW))
