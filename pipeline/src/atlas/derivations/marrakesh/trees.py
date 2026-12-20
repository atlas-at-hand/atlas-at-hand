"""Trees of Marrakesh: the date palms of the palm grove, the olive groves that the khettaras watered, the orchards of the
Agdal and the Menara in rows, the gardens of the palaces, the trees in the courts of the riads, and today's parks and
avenues.

Nobody mapped each palm or grove, so they are laid out by chance inside the areas drawn in
content/marrakesh/geography.yaml, as Fez's are (fez/trees.py). A tree lasts until today's houses reach it, and a tree in
the court of a house lasts as long as the house.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.damascus.trees import _tracts
from atlas.derivations.delhi.trees import dry
from atlas.derivations.fez.trees import REACH, _near, courts, groves, inner, orchard

# Metres between the palms of the palm grove where they stand, and the share of the ground they stand on. The palms stand
# in clumps over bare ground and fields, thinner than the eye expects from afar.
PALMS, SHARE = 15.0, 0.42
# The palm grove was planted around the Almoravid camp, and most of it was there by this year.
PLANTED = 1100


def plant(green: list, avenues: list, geography: dict, waters, buildings: list[Building], standing: list[Building], fray) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1070)
    rng = trees.rng
    trees.parks(green, {"round": 0.45, "palm": 0.35, "cypress": 0.1, "olive": 0.1})
    trees.avenues(avenues)
    # The courts of a landmark lie inside its ground, where no tree would stand, so their trees are kept apart.
    inside = []
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        points = orchard(shape, garden["rows"], rng) if "rows" in garden else scatter(shape, int(shape.area / garden.get("spread", 200)), rng)
        olives = garden.get("olives", 0.0)
        for x, y in points:
            throw = rng.random()
            kind = "olive" if throw < olives else "palm" if throw < olives + garden.get("palms", 0.05) else "cypress" if rng.random() < 0.08 else "round"
            tall, start, end = rng.uniform(6, 12), first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW)
            if kind == "palm":
                tall = rng.uniform(9, 16)
            if garden.get("court"):
                inside.append((round(x, 1), round(y, 1), round(float(tall) * 0.7, 1), TREES[kind], start, end))
            else:
                trees.add(x, y, tall, kind, start, end)
    near = _near(standing)
    palms = shapely.union_all([place.area(area) for area in geography["palms"]])
    grove(trees, palms, near)
    olives = shapely.union_all([place.area(area) for area in geography["olives"]]).difference(palms)
    groves(trees, olives, near, {"olive": 1.0}, angle=8.0, poplars=0.0, first=(1130, 0.4))
    inner(trees, fray, geography, near)
    rows = dry(trees.all(), waters)
    return np.concatenate([rows, courts(buildings, np.random.default_rng(1565)), np.array(inside, float).reshape(-1, 6)])


def grove(trees: Planting, land: BaseGeometry, near) -> None:
    """Date palms in clumps over the palm grove, each until today's houses reach it."""
    rng, (tree, starts) = trees.rng, near
    x0, y0, x1, y1 = land.bounds
    x, y = (v.ravel() for v in np.meshgrid(np.arange(x0, x1, PALMS), np.arange(y0, y1, PALMS)))
    x, y = x + rng.normal(0, PALMS * 0.3, x.size), y + rng.normal(0, PALMS * 0.3, y.size)
    keep = (np.maximum(np.abs(x), np.abs(y)) < place.HALF * 0.97) & shapely.contains_xy(land, x, y)
    for px, py in zip(x[keep], y[keep], strict=True):
        if rng.random() > SHARE * 2 * _tracts(px + 3000, py - 2000):
            continue
        start = PLANTED + int(rng.integers(0, 40)) if rng.random() < 0.7 else int(rng.integers(PLANTED, 1900))
        found = tree.query_ball_point((px, py), REACH)
        end = int(min(starts[found])) if found else place.NOW
        if end - start < 30:
            continue
        trees.add(px, py, rng.uniform(8, 17), "palm", start, end)
