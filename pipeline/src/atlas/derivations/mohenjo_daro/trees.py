"""Trees around Mohenjo-daro: the woods along the river, the trees of fields and villages, and today's.

Forests of tamarisk, acacia and poplar grow on the ground that the Indus floods, and the animals on the city's seals, such
as the tiger, the rhinoceros and the elephant, lived in such country. Nobody mapped them, so they are laid out by chance: thick
along the river of each age, thin on the plain, and cut for the fields of the villages. Date palms and shade trees stand around
the houses. The years of each are estimates.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.delhi.trees import dry

# Groups of trees along the river of each age and on the open plain.
RIVERSIDE, PLAIN = 520, 1500
# How far from the water the woods reach, in metres.
REACH = 1300.0


def plant(green: list, geography: dict, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry) -> np.ndarray:
    trees = Planting(shapely.Polygon(), buildings, seed=1931)
    rng = trees.rng
    trees.parks(green, {"round": 0.8, "palm": 0.2})
    shapely.prepare(town)
    courses = [entry for entry in geography["waters"]["wet"] if entry.get("woods")]
    spans = [(place.line(e["line"]), e["width"], place.year(e["from"]), place.year(e["to"])) for e in courses]
    for line, width, start, end in spans:
        for _ in range(RIVERSIDE):
            at = line.interpolate(rng.uniform(0, line.length))
            turn, away = rng.uniform(0, 2 * np.pi), width / 2 + rng.exponential(REACH / 2)
            x, y = at.x + np.cos(turn) * away, at.y + np.sin(turn) * away
            if shapely.contains_xy(town, x, y):
                continue
            for dx, dy in rng.normal(0, 38, (int(rng.integers(6, 15)), 2)):
                trees.add(x + dx, y + dy, rng.uniform(4, 10), "olive" if rng.random() < 0.4 else "round", start + int(rng.integers(0, 40)), min(end + int(rng.integers(0, 60)), place.NOW))
    first = place.here().first
    for x, y in rng.uniform(-place.HALF, place.HALF, (PLAIN, 2)):
        if shapely.contains_xy(town, x, y):
            continue
        # Thorn trees of the open plain, thinned out for the canals' fields.
        cut = int(rng.integers(1700, 1935)) if rng.random() < 0.6 else place.NOW
        for dx, dy in rng.normal(0, 55, (int(rng.integers(2, 7)), 2)):
            trees.add(x + dx, y + dy, rng.uniform(3.5, 7.5), "olive" if rng.random() < 0.55 else "round", first, cut)
    for entry in geography["groves"]:
        shape = place.area(entry["area"])
        x0, y0, x1, y1 = shape.bounds
        start, end = place.year(entry["from"]), place.year(entry["to"])
        for x, y in rng.uniform((x0, y0), (x1, y1), (int((x1 - x0) * (y1 - y0) / entry["spread"]), 2)):
            if shapely.contains_xy(shape, x, y):
                trees.add(x, y, rng.uniform(7, 14), str(rng.choice(entry["kinds"])), start, end)
    # Shade trees and palms by the houses of the villages, of every age.
    for b in standing:
        if rng.random() < 0.16:
            _beside(trees, b, max(b.start, 1900), place.NOW)
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        years = [place.year(year) for year, share in entry["levels"] if share > 0]
        last = place.NOW if entry["levels"][-1][1] else place.year(entry["levels"][-1][0])
        for _ in range(int(entry["radius"] / 5)):
            a, r = rng.uniform(0, 2 * np.pi), entry["radius"] * rng.uniform(0.3, 1.8)
            palm = rng.random() < 0.45
            trees.add(x + np.cos(a) * r, y + np.sin(a) * r, rng.uniform(8, 13), "palm" if palm else "round", min(years), last)
    # Today's water counts like that of every other age, as trees stood where the river has come since.
    return dry(trees.all(), SimpleNamespace(ages=[*waters.ages, (place.NOW, waters.today)]))


def _beside(trees: Planting, b: Building, start: int, end: int) -> None:
    rng = trees.rng
    x, y = shapely.get_coordinates(b.shape.centroid)[0]
    a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 18)
    palm = rng.random() < 0.3
    trees.add(x + np.cos(a) * r, y + np.sin(a) * r, rng.uniform(8, 13), "palm" if palm else "round", start, end)
