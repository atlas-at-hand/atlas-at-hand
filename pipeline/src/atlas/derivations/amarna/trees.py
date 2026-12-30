"""Trees of Amarna: palms on the banks and around the villages as at Memphis (memphis/trees.py), and those in the gardens and yards of
Akhenaten's city, which stood for so few years that the planting of the other cities passes over them."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.trees import Built, scatter
from atlas.derivations.memphis import trees as memphis

# A garden that lasted for fewer years than this is planted here.
SHORT = 60


def plant(green: list, geography: dict, valley: BaseGeometry, waters: Waters, houses: list[Building], closed: list[Building], yards: list[tuple[float, float, int, int]]) -> np.ndarray:
    """`closed` is the ground of the landmarks. Short-lived gardens may lie on it, because they were drawn in the courts of palaces."""
    brief = [g for g in geography["gardens"] if place.year(g["to"]) - place.year(g["from"]) < SHORT]
    lasting = {**geography, "gardens": [g for g in geography["gardens"] if g not in brief]}
    return np.concatenate([memphis.plant(green, lasting, valley, waters, houses + closed), gardens(brief, houses, yards)])


def gardens(brief: list[dict], houses: list[Building], yards: list[tuple[float, float, int, int]]) -> np.ndarray:
    """The trees of the city's gardens and yards. They were brought there half grown and dried up once nobody watered them."""
    rng, built = np.random.default_rng(1346), Built(houses)
    rows = [(x, y, rng.uniform(3.5, 7.5), rng.choice(["round", "palm"], p=[0.7, 0.3]), start, end) for x, y, start, end in yards]
    for garden in brief:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden["spread"]), rng):
            start = first + int(rng.integers(0, 2))
            if not built.taken(x, y, start, last):
                rows.append((x, y, rng.uniform(4, 8), rng.choice(["round", "palm"], p=[0.55, 0.45]), start, last))
    return np.array([(round(x, 1), round(y, 1), round(high, 1), TREES[kind], start, end) for x, y, high, kind, start, end in rows], float).reshape(-1, 6)
