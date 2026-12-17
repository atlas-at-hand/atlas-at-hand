"""Trees of Baghdad: the date palms of the gardens along the Tigris, the caliphs' and pashas' gardens, and today's parks.

Where each palm stood is drawn by chance inside the land that the river waters, thickest near the water.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Date palms stand in groves. The round ones are citrus, pomegranates, mulberries and, since the 20th century, eucalyptus.
GROVE = {"palm": 0.8, "round": 0.2}


def plant(green: list, avenues: list, geography: dict, valley: BaseGeometry, waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1258)
    rng = trees.rng
    trees.parks(green, {"palm": 0.45, "round": 0.55})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(GROVE), p=[0.6, 0.4])
            trees.add(x, y, rng.uniform(7, 15), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    groves(trees, valley, waters)
    return trees.all()


def groves(trees: Planting, valley: BaseGeometry, waters, count: int = 3800) -> None:
    """Groups of palms over the watered land, most of them within two kilometres of the river."""
    rng = trees.rng
    river = waters.today.buffer(0)
    shapely.prepare([valley, river])
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (count, 2))):
        at = shapely.Point(x, y)
        if not valley.contains(at) or rng.random() < min(0.9, river.distance(at) / 3000):
            continue
        # Some groves are old and gone, some came later, and most stood until the city reached them.
        start, end = (750, int(rng.integers(1100, 1400))) if i % 4 == 0 else (int(rng.integers(750, 1700)), int(rng.integers(1950, 2400)))
        for dx, dy in rng.normal(0, 42, (int(rng.integers(6, 18)), 2)):
            spot = shapely.Point(x + dx, y + dy)
            if not valley.contains(spot):
                continue
            kind = rng.choice(list(GROVE), p=list(GROVE.values()))
            trees.add(spot.x, spot.y, rng.uniform(9, 16) if kind == "palm" else rng.uniform(5, 10), kind, start, min(end, place.NOW) if end < 2030 else place.NOW)
