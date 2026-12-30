"""Trees of Jericho: the wild trees of the first oasis, its palms and orchards, the balsam of the kings, bananas, today's plantations and parks, and the
thicket along the Jordan.

Nobody mapped the gardens of the past, so they are laid out by chance. How large the oasis was in each age is an estimate (`oasis` in
content/jericho/geography.yaml): the land near the spring was watered first and longest.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.jericho import oasis

# Square metres per tree and the kinds of trees in the gardens near the spring and in the palm groves farther out.
GARDENS, GROVES = (330, {"palm": 0.4, "round": 0.6}), (520, {"palm": 0.8, "round": 0.2})
# How near to the spring the gardens lie (oasis.py), and the metres across a grove or an open field.
NEAR, GROVE = 0.72, 230.0
# Square metres per tree of the wild oasis.
WILD = 900
# Balsam is a bush of about a metre, drawn as low round trees in rows this far apart.
BALSAM_GAP = 5.0


def plant(green: list, outer: list, thicket: BaseGeometry, geography: dict, near: np.ndarray, waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=8300)
    rng = trees.rng
    trees.parks(green, {"palm": 0.35, "round": 0.5, "pine": 0.15})
    # The parks of today are young: before them this was desert or orchard.
    trees.rows = [(*row[:4], int(rng.integers(1965, 1995)), row[5]) for row in trees.rows]
    _oasis(trees, geography, near)
    wild = place.area(geography["oasis"]["wild"])
    for x, y in scatter(wild, int(wild.area / WILD), rng):
        kind = "round" if rng.random() < 0.7 else "palm"
        trees.add(x, y, _tall(kind, rng), kind, place.here().first, int(rng.integers(-8000, -2500)))
    for garden in geography["balsam"]:
        _rows(trees, garden)
    for plot in outer:
        # Plantations of date palms in the plain, nearly all of them since the 1980s.
        for x, y in scatter(plot, int(plot.area / 480), rng):
            trees.add(x, y, rng.uniform(6, 11), "palm" if rng.random() < 0.85 else "round", int(rng.integers(1975, 2015)), place.NOW)
    for x, y in scatter(thicket, int(thicket.area / 420), rng):
        trees.add(x, y, rng.uniform(3, 10), "round", place.here().first, place.NOW if rng.random() < 0.55 else int(rng.integers(1955, 1985)))
    return trees.all()


def _oasis(trees: Planting, geography: dict, near: np.ndarray) -> None:
    """Groves and gardens with open fields between them, each tree for the years in which its ground was watered."""
    rng, watered = trees.rng, oasis.shares(geography)
    step = 2 * place.HALF / len(near)
    waves = ndimage.gaussian_filter(rng.standard_normal(near.shape), GROVE / step / 2)
    waves /= waves.std()
    for (spread, kinds), low, high in ((GARDENS, NEAR, 1.01), (GROVES, 0.04, NEAR)):
        rows, columns = np.nonzero((near >= low) & (near < high) & (waves > -0.1))
        picked = rng.integers(0, len(rows), int(len(rows) * step * step / spread))
        x = (columns[picked] + rng.random(len(picked))) * step - place.HALF
        y = place.HALF - (rows[picked] + rng.random(len(picked))) * step
        names = rng.choice(list(kinds), len(picked), p=list(kinds.values()))
        own = np.round(oasis.at(near, x, y) + rng.uniform(-0.04, 0.01, len(picked)), 2)
        years = {n: oasis.spans(watered, n) for n in np.unique(own)}
        for a, b, kind, n in zip(x, y, names, own, strict=True):
            for start, end in years[n]:
                end = end if end == place.NOW else end + int(rng.integers(0, 12))
                if end - start >= 20:
                    trees.add(a, b, _tall(kind, rng), str(kind), start + int(rng.integers(0, 12)), end)


def _tall(kind: str, rng: np.random.Generator) -> float:
    return rng.uniform(8, 17) if kind == "palm" else rng.uniform(3.5, 7.5)


def _rows(trees: Planting, garden: dict) -> None:
    shape, turn = place.area(garden["area"]), np.radians(garden["turn"])
    x0, y0 = shape.centroid.coords[0]
    reach = np.sqrt(shape.area)
    u, v = (g.ravel() for g in np.meshgrid(np.arange(-reach, reach, BALSAM_GAP), np.arange(-reach, reach, BALSAM_GAP)))
    x, y = x0 + u * np.cos(turn) - v * np.sin(turn), y0 + u * np.sin(turn) + v * np.cos(turn)
    for a, b in np.column_stack([x, y])[shapely.contains_xy(shape, x, y)]:
        trees.add(a, b, trees.rng.uniform(1.0, 1.6), "round", place.year(garden["from"]), place.year(garden["to"]))
