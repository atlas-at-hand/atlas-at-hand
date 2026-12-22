"""The houses of Ava, Amarapura and old Mandalay, of which nobody knows each, so they are estimates (hanoi/fabric.py lays them out).

Nearly everyone lived in a house of bamboo or teak on posts, under thatch, in a yard of its own. Only palaces and monasteries were
allowed tiered roofs, and few people but foreign merchants built in brick before 1885. After it brick, plaster and iron sheets spread.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.hanoi.fabric import _placed
from atlas.derivations.kyoto.fabric import inner

# The share of brick houses in a town before the British came, and of plastered ones after.
BRICK, PLASTER = 0.05, 0.3


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "teak":
        # Halls of dark teak in the yards of the palace, each a little differently placed.
        hall = _placed(inner(shape, rng.uniform(0.24, 0.42), long=rng.uniform(1.5, 2.6)), shape, rng)
        return roofed(Building(hall, "jiin", rng.uniform(5, 8), start, end, seed=seed), 0.7)
    if style == "barracks":
        # Long barracks and bungalows of the garrison, raised on posts.
        return roofed(Building(_placed(inner(shape, rng.uniform(0.12, 0.22), long=3.2), shape, rng), "villa", rng.uniform(5, 7.5), start, end, seed=seed, paved=False), 0.55)
    if style == "bamboo":
        if start >= 1880 and throw < PLASTER:
            return roofed(Building(inner(shape, 0.3, long=1.5), "plastered", rng.choice([4.2, 7.0]), start, end, seed=seed, paved=False), 0.5)
        if throw < BRICK:
            return roofed(Building(inner(shape, 0.28, long=1.5), "courtyard", rng.uniform(4, 6.5), start, end, seed=seed, paved=False), 0.5)
        return roofed(Building(inner(shape, 0.24, long=1.6), "kayabuki", rng.uniform(3.6, 5), start, end, seed=seed), 0.8)
    raise ValueError(f"no house of style {style}")
