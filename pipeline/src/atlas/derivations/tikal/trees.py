"""The forest of Tikal: before the city, thinner while people lived here, and over the ruins after them.

The first farmers cut clearings into a closed forest. As the city grew, the dry land around it became fields, gardens and
firewood lots, until in the 9th century hardly any old forest was left near the centre. The swamps kept their low
scrub. When the people had gone, the forest came back within a few generations, and today it covers all of
the national park. `clearing` in content/tikal/geography.yaml says how much was cut by year and distance, and between which
years it grew back; which piece was cut when is drawn by chance, in patches a few hundred metres wide.

A wood is stored as stands of 16 trees (city/trees.py), each with the years it stood. Stands leave out trees that would
grow on a house, a road or in a pond. Along the great reservoirs single trees stood through all the years of the city, as the
plants' traces in their mud show (Lentz and others 2021).
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage

from atlas.derivations.city import place
from atlas.derivations.city.trees import ORDER, STAND, TREES, Planting
from atlas.derivations.tikal import relief

# Square metres for each tree: near the middle, and beyond `NEAR` metres, where one tree stands for three.
CLOSE, WIDE, NEAR = 62.0, 175.0, 3000.0
# How high the trees stand, on the ridges and in the swamps, and those that came back after the city.
RIDGE, SWAMP = (19.0, 33.0), (5.0, 9.5)
# Cells of the pictures of years, in metres, and how wide the patches are that were cut together.
CELL, PATCH = 13.0, 260.0
# Trees keep this far from houses, in metres, and a house's own trees come back within so many years of its end.
YARD, AFTER = 12.0, (15, 90)
# Trees on the banks of the reservoirs: one for so many square metres of a strip this wide.
GROVE, STRIP = 60.0, 22.0
# The Great Plaza of Tikal, on the city's plane.
MIDDLE = (-60.0, 0.0)


def _picture(shapes: list[tuple], fill: float, dtype="float32") -> np.ndarray:
    cells = int(2 * place.HALF / CELL)
    if not shapes:
        return np.full((cells, cells), fill, dtype)
    return rasterize(shapes, out_shape=(cells, cells), transform=Affine(CELL, 0, -place.HALF, 0, -CELL, place.HALF), fill=fill, all_touched=True, dtype=dtype)


def _at(grid: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    n = grid.shape[0]
    return grid[np.clip(((place.HALF - y) / CELL).astype(int), 0, n - 1), np.clip(((x + place.HALF) / CELL).astype(int), 0, n - 1)]


def _patches(rng: np.random.Generator) -> np.ndarray:
    """A number between 0 and 1 for each cell, near to those beside it."""
    cells = int(2 * place.HALF / CELL)
    noise = ndimage.gaussian_filter(rng.normal(size=(cells, cells)), PATCH / CELL / 2.2)
    noise = noise / noise.std() + rng.normal(0, 0.25, noise.shape)
    ranks = np.searchsorted(np.sort(noise.ravel()[::7]), noise) / (noise.size / 7)
    return np.clip(ranks, 0, 1)


def cut(clearing: dict, x: np.ndarray, y: np.ndarray, rank: np.ndarray, middle: tuple[float, float] = MIDDLE) -> np.ndarray:
    """The year in which the forest of each place was cut, or infinity where it never was. Distances count from `middle`."""
    years = np.array([place.year(v) for v in clearing["years"]], float)
    far = np.array([row["at"] for row in clearing["shares"]], float)
    table = np.array([row["cut"] for row in clearing["shares"]], float)
    away = np.hypot(x - middle[0], y - middle[1])
    # The share cut by each of the years at each place, and then the year at which it passes the place's rank.
    shares = np.stack([np.interp(away, far, table[:, i]) for i in range(len(years))])
    out = np.full(x.shape, np.inf)
    out[rank <= shares[0]] = years[0]
    for i in range(1, len(years)):
        now = (rank > shares[i - 1]) & (rank <= shares[i])
        out[now] = (years[i - 1] + (years[i] - years[i - 1]) * (rank - shares[i - 1]) / np.maximum(shares[i] - shares[i - 1], 1e-6))[now]
    return out


def forest(geography: dict, land: np.ndarray, buildings: list, taken: list[tuple], water, fields: list, seed: int = 869,
           ridges: tuple = RIDGE, swamps: tuple = SWAMP, middle: tuple[float, float] = MIDDLE, close: float | None = None) -> np.ndarray:
    """Stands of trees for buildings.write. `buildings` holds every house, `taken` areas with the years in which no tree
    grew there, `water` the ponds of today and before, and `fields` the open land of today. The trees are as high as
    `ridges` says where `land` is dry, and as `swamps` says elsewhere. The forest is cut around `middle` first.
    With `close`, every tree stands for itself up to about that many metres, with an uneven edge, instead of in a square."""
    rng = np.random.default_rng(seed)
    rank = _patches(rng)
    first = place.here().first - 11
    ancient = [b for b in buildings if b.start < 1500]
    shapes = [(b.shape.buffer(YARD), b.start, b.end) for b in ancient] + [(s, a, b) for s, a, b in taken if a < 1500]
    # The first year in which a cell was built on, and the last: what is drawn last counts.
    begun = _picture([(s, a) for s, a, _ in sorted(shapes, key=lambda t: -t[1])], np.inf)
    left = _picture([(s, b) for s, _, b in sorted(shapes, key=lambda t: t[2])], -np.inf)
    later = [(b.shape.buffer(YARD * 0.7), b.start) for b in buildings if b.start >= 1500] + [(s, a) for s, a, _ in taken if a >= 1500] + [(f, 1980) for f in fields]
    opened = _picture(sorted(later, key=lambda t: -t[1]), place.NOW)
    wet = _picture([(water.buffer(4), 1)], 0, "uint8") > 0
    rows = []
    for square, inside in ((CLOSE, True), (WIDE, False)):
        side = STAND * float(np.sqrt(square))
        edge = place.HALF * 0.97
        xs, ys = np.meshgrid(np.arange(-edge, edge, side), np.arange(-edge, edge, side))
        x, y = xs.ravel(), ys.ravel()
        near = np.maximum(np.abs(x), np.abs(y)) < NEAR if close is None else np.hypot(x, y) < close * (0.8 + 0.4 * _at(rank, x, y))
        x, y = x[near == inside], y[near == inside]
        x, y = x + rng.uniform(-side, side, len(x)) * 0.12, y + rng.uniform(-side, side, len(y)) * 0.12
        ridge = relief.sample(land, x, y)
        # In the swamps the scrub was hardly touched, but for their edges.
        place_rank = 1 - (1 - _at(rank, x, y)) * np.clip(ridge * 1.6, 0, 1)
        felled = np.minimum(cut(geography["clearing"], x, y, place_rank, middle), _at(begun, x, y) - 5)
        back = np.maximum(rng.triangular(*geography["clearing"]["back"], len(x)), _at(left, x, y) + rng.uniform(*AFTER, len(x)))
        back = np.maximum(back, felled + 40)
        tall = np.where(ridge > 0.5, rng.uniform(*ridges, len(x)), rng.uniform(*swamps, len(x))) * np.where((ridge > 0.3) & (ridge <= 0.5), 1.6, 1)
        ends = _at(opened, x, y)
        # Which of its trees a stand has: none in the water, on a house or on a plaza.
        tx, ty = x[:, None] + ORDER[None, :, 0] * side / STAND, y[:, None] + ORDER[None, :, 1] * side / STAND
        bits = 1 << np.arange(STAND * STAND)
        dry = ~_at(wet, tx, ty)
        kinds = TREES["round"] + 8 * np.where(ridge > 0.5, TREES["palm"], TREES["round"]) + 64 * rng.integers(0, 3, len(x))
        always = ~np.isfinite(felled)
        for start, end, own in (
            (np.full(len(x), first), np.where(always, ends, felled), np.where(always[:, None], _at(begun, tx, ty) > 2000, _at(begun, tx, ty) - 5 >= felled[:, None])),
            (np.where(always, place.NOW, back), ends, _at(left, tx, ty) <= back[:, None] + 5),
        ):
            own = own & dry & (_at(opened, tx, ty) >= ends[:, None])
            mask = (own * bits).sum(axis=1)
            good = (end - start >= 10) & (mask > 0)
            rows.append(np.column_stack([np.round(x, 1), np.round(y, 1), np.round(tall, 1), kinds, mask, np.full(len(x), round(side, 1)), start.astype(int), np.minimum(end, place.NOW).astype(int)])[good])
    return np.concatenate(rows)


def gardens(lived: list[tuple], pools: list[tuple], buildings: list, water, geography: dict, seed: int = 695) -> np.ndarray:
    """Single trees: fruit trees and palms around the courts while people lived there, and the groves on the banks of the reservoirs."""
    trees = Planting(water, buildings, seed=seed)
    rng = trees.rng
    for x, y, start, end in lived:
        for _ in range(int(rng.integers(1, 4))):
            a, far = rng.uniform(0, 2 * np.pi), rng.uniform(19, 34)
            palm = rng.random() < 0.35
            trees.add(x + np.cos(a) * far, y + np.sin(a) * far, rng.uniform(7, 12) if palm else rng.uniform(6, 14), "palm" if palm else "round", start, end)
    plazas = shapely.union_all([place.area(p["area"]) for p in geography["plazas"]])
    for shape, start, end in pools:
        bank = shape.buffer(STRIP).difference(shape.buffer(3)).difference(plazas)
        x0, y0, x1, y1 = bank.bounds
        for a, b in rng.uniform((x0, y0), (x1, y1), (int((x1 - x0) * (y1 - y0) / GROVE), 2)).tolist():
            if bank.contains(shapely.Point(a, b)):
                trees.add(a, b, rng.uniform(9, 20), "round", start, end)
    return trees.all()
