"""Trees of Babylon: the date palms along the Euphrates and its canals, the gardens inside the walls, and today's parks.

Where each palm stood is drawn by chance inside the land that the river waters, thickest near the water of its age.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.trees import Planting, scatter

# Date palms stand in groves, with pomegranates, figs and citrus under them.
GROVE = {"palm": 0.8, "round": 0.2}
# Groups of palms, and how many of them the plain keeps far from the river, in metres.
GROUPS, FAR = 3600, 2600


def plant(green: list, avenues: list, geography: dict, valley: BaseGeometry, waters: Waters, buildings: list[Building]) -> np.ndarray:
    # A tree stands on land in its own years: _wet looks at the water of each age, so nothing is closed here for all of them.
    trees = Planting(shapely.Polygon(), buildings, seed=562)
    rng = trees.rng
    trees.parks(green, {"palm": 0.5, "round": 0.5})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(GROVE), p=[0.65, 0.35])
            trees.add(x, y, rng.uniform(7, 15), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    old, now = waters.ages[0][1], waters.today
    moved = place.year(geography["river"]["old"]["until"])
    shapely.prepare([valley, old, now])
    first = place.here().first
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))):
        at, ancient = shapely.Point(x, y), i % 2 == 0
        river = old if ancient else now
        if not valley.contains(at) or rng.random() < min(0.93, river.distance(at) / FAR):
            continue
        if ancient:
            # Palms of the ancient plain. Many went as its canals silted up.
            start, end = int(rng.integers(first, -400)) if rng.random() < 0.6 else first, int(rng.integers(-100, moved))
        else:
            start, end = int(rng.integers(moved, 1700)), int(rng.integers(1950, 2400))
        for dx, dy in rng.normal(0, 40, (int(rng.integers(6, 17)), 2)):
            kind = rng.choice(list(GROVE), p=list(GROVE.values()))
            trees.add(x + dx, y + dy, rng.uniform(9, 16) if kind == "palm" else rng.uniform(5, 10), kind, start, end if end < 2030 else place.NOW)
    return _dry(trees.all(), waters)


def _dry(rows: np.ndarray, waters: Waters) -> np.ndarray:
    """The trees without those that would stand in the water of any of their years."""
    if not len(rows):
        return rows
    starts = [place.here().first, *(until + 1 for until, _ in waters.ages)]
    spans = [*zip(starts, [*starts[1:], place.NOW], strict=True)]
    keep = np.ones(len(rows), bool)
    for (start, end), shape in zip(spans, [*(shape for _, shape in waters.ages), waters.today], strict=True):
        shape = shape.buffer(3)
        shapely.prepare(shape)
        during = (rows[:, 4] < end) & (rows[:, 5] > start)
        keep &= ~(during & shapely.contains_xy(shape, rows[:, 0], rows[:, 1]))
    return rows[keep]
