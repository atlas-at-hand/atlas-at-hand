"""Trees of the valley of Teotihuacan: oaks and pines on its hills, trees by the springs and along the rivers, and today's parks.

How the woods of each age lay is an estimate. Oaks and pines covered the hills before the city, and scrub took much of their place.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Above this height in metres the ground is hill, with the woods of the valley's edges.
HILLS = 2345.0


def plant(green: list, geography: dict, waters: Dry, whole, rivers, heights: ground.Ground, buildings: list[Building]) -> np.ndarray:
    trees = Planting(whole, buildings, seed=750)
    trees.parks(green, {"round": 0.7, "pine": 0.12, "cypress": 0.18})
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), trees.rng):
            kind = trees.rng.choice(["round", "cypress"], p=[0.75, 0.25])
            trees.add(x, y, trees.rng.uniform(7, 15), kind, first + int(trees.rng.integers(0, 15)), min(last + int(trees.rng.integers(0, 20)), place.NOW))
    _banks(trees, rivers, waters)
    _country(trees, waters, heights)
    return trees.all()


def _banks(trees: Planting, rivers, waters: Dry) -> None:
    """Willows and cypresses along the rivers, which hold their banks, cut and grown again through the ages."""
    rng = trees.rng
    for edge in place.polygons(rivers.buffer(6)):
        for at in np.arange(0, edge.exterior.length, 26.0):
            if rng.random() > 0.5:
                continue
            x, y = edge.exterior.interpolate(at + rng.uniform(-8, 8)).coords[0]
            start = int(rng.integers(place.here().first, 1850))
            start = max(start, (waters.since(shapely.Point(x, y)) or start) + 5)
            for first in (start, start + 700, start + 1500):
                if first < place.NOW - 20:
                    trees.add(x + rng.normal(0, 2), y + rng.normal(0, 2), rng.uniform(7, 13), "cypress" if rng.random() < 0.3 else "round", first, min(first + int(rng.integers(250, 700)), place.NOW))


def _country(trees: Planting, waters: Dry, heights: ground.Ground, count: int = 5200) -> None:
    """Groups of trees over the whole country, most of them on the hills, and thinner in every age that needed more wood and fields."""
    rng = trees.rng
    spots = rng.uniform(-place.HALF, place.HALF, (count, 2))
    high = heights.at(spots[:, 0], spots[:, 1])
    for (x, y), z in zip(spots, high, strict=True):
        hill = z > HILLS + rng.normal(0, 12)
        if not hill and rng.random() < 0.72:
            continue
        # Half of the groups go before or with the great city, and others come after it.
        throw = rng.random()
        if throw < 0.5:
            start, end = place.here().first - 5, int(rng.integers(-100, 600))
        elif throw < 0.8:
            start, end = int(rng.integers(620, 1200)), int(rng.integers(1550, 1950))
        else:
            start, end = place.here().first - 5 if rng.random() < 0.5 else int(rng.integers(700, 1900)), place.NOW
        kind = rng.choice(["round", "pine"], p=[0.6, 0.4] if z > HILLS + 120 else [0.93, 0.07])
        for dx, dy in rng.normal(0, 42, (int(rng.integers(4, 12)) if hill else int(rng.integers(1, 6)), 2)):
            since = waters.since(shapely.Point(x + dx, y + dy))
            first = max(start + int(rng.integers(0, 6)), since + 10 if since is not None else start)
            if end - first > 30:
                trees.add(x + dx, y + dy, rng.uniform(9, 17) if kind == "pine" else rng.uniform(4, 9), kind, first, end)
