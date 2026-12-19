"""Trees of Angkor: the forest that grew over the city after the court left, the trees of the house gardens, the sugar
palms of the rice fields, and the great trees in the ruins of Ta Prohm and other temples left to the forest.

Where the forest stands today comes from the model of the surface (relief.py), and each tree takes its height from how
high the forest stands there. When it grew back is not known for each place: here it comes between `REGROWTH`, earlier
where the city emptied first. Before that the plain was rice fields with sugar palms on their banks, and fruit trees
and palms stood around the houses (fabric.py).
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.angkor import relief
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Square metres of forest for each tree, near the middle and far from it.
FOREST, FAR_FOREST = 110.0, 260.0
# The years between which the forest came back.
REGROWTH = (1460, 1520, 1700)
# The kinds of the trees around the medieval houses.
GARDEN = {"round": 0.55, "palm": 0.45}
# One great tree in the ruins left to the forest for so many square metres.
GREAT = 700.0
# Sugar palms in the fields: one per so many square metres, from the year rice was grown on the plain.
PALMS = 1400.0


def plant(green: list, canopy: ground.Ground, water, buildings: list[Building], gardens: list, overgrown: list, kept: list) -> np.ndarray:
    """`kept` holds areas kept clear after the court left, each with the year until which no forest grew there."""
    trees = Planting(water, buildings, seed=1186)
    rng = trees.rng
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    # The forest of today, a tree at a time, as high as the forest stands there.
    step = 2 * place.HALF / canopy.all.shape[0]
    x, y = ground.centres(place.HALF, canopy.all.shape[0])
    high = canopy.all >= relief.CANOPY
    cells = np.flatnonzero(high.ravel())
    away = np.hypot(x.ravel()[cells], y.ravel()[cells])
    count = rng.poisson(step * step / np.where(away < 6000, FOREST, FAR_FOREST))
    cells = np.repeat(cells, count)
    tx = x.ravel()[cells] + rng.uniform(-step / 2, step / 2, len(cells))
    ty = y.ravel()[cells] + rng.uniform(-step / 2, step / 2, len(cells))
    tall = np.clip(canopy.at(tx, ty) * rng.uniform(0.7, 1.15, len(cells)), 8, 42)
    starts = rng.triangular(*REGROWTH, len(cells)).astype(int)
    for area, until in kept:
        inside = shapely.contains_xy(area, tx, ty)
        starts[inside] = np.maximum(starts[inside], until + rng.integers(0, 80, int(inside.sum())))
    for a, b, h, start in zip(tx.tolist(), ty.tolist(), tall.tolist(), starts.tolist(), strict=True):
        trees.add(a, b, h, "round", start, place.NOW)
    # Today's parks and woods of the map outside the forest, such as the gardens of the town.
    for shape, dense in green:
        for tx, ty in scatter(shape, int(shape.area / (dense * 2)), rng):
            trees.add(tx, ty, rng.uniform(8, 18), "round" if rng.random() < 0.8 else "palm", 1950 + int(rng.integers(0, 50)), place.NOW)
    # Fruit trees and palms around the medieval houses.
    for gx, gy, start, end in gardens:
        kind = "palm" if rng.random() < GARDEN["palm"] else "round"
        trees.add(gx, gy, rng.uniform(7, 15) if kind == "round" else rng.uniform(10, 16), kind, start, end)
    # Sugar palms on the banks of the rice fields, outside the forest, from the first fields of the city on.
    open_land = window.difference(shapely.union_all([water.buffer(5)]))
    spots = np.array(scatter(open_land, int(open_land.area / PALMS), rng)).reshape(-1, 2)
    for tx, ty in spots[canopy.at(spots[:, 0], spots[:, 1]) < relief.CANOPY].tolist():
        trees.add(tx, ty, rng.uniform(10, 18), "palm", int(rng.integers(850, 1250)), place.NOW)
    # The great trees that grow out of the ruins left to the forest: silk-cotton trees and strangler figs.
    for shape in overgrown:
        for tx, ty in scatter(shape, int(shape.area / GREAT), rng):
            trees.add(tx, ty, rng.uniform(22, 36), "round", int(rng.triangular(1500, 1600, 1750)), place.NOW)
    return trees.all()
