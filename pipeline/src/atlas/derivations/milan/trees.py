"""Trees of Milan: today's parks and avenues, the gardens behind the palaces and convents, and the poplars, willows and mulberries
along the ditches of the plain. Their places are drawn by chance."""

from __future__ import annotations

import numpy as np

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

PARKS = {"round": 0.93, "pine": 0.02, "spruce": 0.03, "cypress": 0.02}
HEIGHTS = {"round": (7, 19), "pine": (12, 18), "spruce": (12, 20), "cypress": (9, 16)}


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings)
    rng, add = trees.rng, trees.add
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = str(rng.choice(list(PARKS), p=list(PARKS.values())))
            add(x, y, rng.uniform(*HEIGHTS[kind]), kind, first + int(rng.integers(0, 12)), min(last + int(rng.integers(0, 6)), place.NOW))
    # Rows along the ditches of the fields, which run about north and south or across.
    for x, y in rng.uniform(-place.HALF, place.HALF, (2600, 2)):
        angle = np.radians(rng.choice([12, 102]) + rng.normal(0, 7))
        start = int(rng.choice([rng.integers(-60, 200), rng.integers(1150, 1500), rng.integers(1550, 1800)]))
        end = min(start + int(rng.integers(350, 700)), 1965) if start < 1550 else int(rng.integers(1935, 1985))
        for i in range(int(rng.integers(5, 15))):
            step = i * 11 + rng.uniform(-2, 2)
            add(x + np.sin(angle) * step, y + np.cos(angle) * step, rng.uniform(8, 19), "round", start, end)
    trees.country(1500, {"round": 1.0})
    return trees.all()
