"""The forest of Palenque: cut around the city, grown over its ruins, and cut again for the pastures of the 20th century.

The forest before, during and after the city is drawn as Tikal's is (tikal/trees.py), around Palenque's own plaza. In the
20th century the plain was cleared for cattle, and the hills in part. When each piece went is drawn by chance in patches, most of it
between 1940 and 1985, and only the forest of the national park and some patches in the hills stay. Pastures keep single trees
and rows along their fences.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import ground, place
from atlas.derivations.city.trees import Planting

# The cells of land that were cleared together, in metres, and how wide the patches are.
CELL, PATCH = 130.0, 520.0
# When the land was cleared: the middle and the spread of the years, the first and the last.
CLEARED = (1962, 15, 1895, 1995)
# The share that is cleared by now in the plain and in the hills, which begin about this many metres over the sea.
PLAIN, HILLS, HIGH = 0.94, 0.6, 170.0
# Around the town of 1567 there were fields from early on, within this many metres of its church.
FIELDS = 900.0
# One tree for so many square metres of pasture.
SPARSE = 21_000.0


def pastures(geography: dict, heights: ground.Ground, park: BaseGeometry, seed: int = 1960) -> list[tuple[BaseGeometry, int, int]]:
    """The land cleared after the city, each piece with its first year and its last, which is now."""
    rng = np.random.default_rng(seed)
    count = int(2 * place.HALF / CELL)
    at = (np.arange(count) + 0.5) * CELL - place.HALF
    x, y = np.meshgrid(at, at)

    def noise() -> np.ndarray:
        waves = ndimage.gaussian_filter(rng.normal(size=x.shape), PATCH / CELL / 2)
        return np.argsort(np.argsort((waves / waves.std() + rng.normal(0, 0.3, x.shape)).ravel())).reshape(x.shape) / x.size

    high = heights.at(x.ravel(), y.ravel()).reshape(x.shape)
    share = np.interp(high, [HIGH - 60, HIGH + 60], [PLAIN, HILLS])
    kept = prep(park)
    forest = np.array([kept.contains(p) for p in shapely.points(x.ravel(), y.ravel())]).reshape(x.shape)
    middle, spread, first, last = CLEARED
    # What a rank of its own says, on a bell curve made of the ranks.
    turn = np.sqrt(2) * _probit(np.clip(noise(), 0.002, 0.998))
    years = np.clip(middle + spread * turn + np.where(high > HIGH, 9, 0), first, last)
    town = place.spot(geography["towns"][0]["middle"])
    near = np.hypot(x - town[0], y - town[1])
    years = np.where(near < FIELDS, np.interp(near + rng.uniform(-150, 150, x.shape), [150, FIELDS], [1567, 1900]), years)
    gone = (noise() < share) | (near < FIELDS)
    gone &= ~forest
    out = []
    for year in sorted({int(v) // 5 * 5 for v in years[gone].tolist()}):
        here = gone & (years.astype(int) // 5 * 5 == year)
        cells = shapely.box(x[here] - CELL / 2, y[here] - CELL / 2, x[here] + CELL / 2, y[here] + CELL / 2)
        out.append((shapely.union_all(cells), max(year, 1567), place.NOW))
    return out


def _probit(p: np.ndarray) -> np.ndarray:
    """The inverse of the bell curve's sum, over the root of two."""
    from scipy.special import erfinv
    return erfinv(2 * p - 1)


def scattered(cleared: list[tuple[BaseGeometry, int, int]], buildings: list, water: BaseGeometry, lived: list[tuple], seed: int = 21) -> np.ndarray:
    """Single trees: in the pastures of the 20th century, in the town's yards, and around the courts of the city."""
    trees = Planting(water, buildings, seed=seed)
    rng = trees.rng
    for shape, start, end in cleared:
        x0, y0, x1, y1 = shape.bounds
        inside = prep(shape)
        for x, y in rng.uniform((x0, y0), (x1, y1), (int((x1 - x0) * (y1 - y0) / SPARSE), 2)).tolist():
            if not inside.contains(shapely.Point(x, y)):
                continue
            trees.add(x, y, float(rng.uniform(8, 17)), "round", start, end)
            if rng.random() < 0.22:
                # A living fence.
                a = rng.uniform(0, np.pi)
                for k in range(1, int(rng.integers(4, 9))):
                    trees.add(x + np.cos(a) * 13 * k, y + np.sin(a) * 13 * k, float(rng.uniform(5, 9)), "round", start + 5, end)
    for b in buildings:
        if b.start >= 1560 and b.shape.area < 400 and rng.random() < 0.3:
            c, a = b.shape.centroid, rng.uniform(0, 2 * np.pi)
            palm = rng.random() < 0.4
            trees.add(c.x + np.cos(a) * 11, c.y + np.sin(a) * 11, float(rng.uniform(6, 11)), "palm" if palm else "round", b.start, b.end)
    for x, y, start, end in lived:
        for _ in range(int(rng.integers(1, 3))):
            a, far = rng.uniform(0, 2 * np.pi), rng.uniform(17, 24)
            palm = rng.random() < 0.35
            trees.add(x + np.cos(a) * far, y + np.sin(a) * far, float(rng.uniform(6, 13)), "palm" if palm else "round", start, end)
    return trees.all()
