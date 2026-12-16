"""The houses of Byzantion and of the Byzantine city. Nobody knows each of them, so they are estimates (city/quarters.py)."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import LOT, Quarter, laid_out, quarters, streets

# The emperors' city had other houses than the Greek one before it, and the crowded blocks of its first centuries did not return.
CAPITAL, SHRUNKEN = 330, 700
# Country houses of the Roman age, and farmhouses since the Middle Ages.
FARMS = (((-100, 350, 560, 900), 190, (16, 32)), ((900, 1200, 1204, 1453), 110, (12, 22)), ((1500, 1800, 1930, 1965), 260, (10, 20)))


def byzantine(geography: dict, sea: BaseGeometry, walls: BaseGeometry, seed: int = 330) -> list[Building]:
    """`sea` is the water before any land was won from it."""
    closed = shapely.union_all([streets(geography, until=1400), walls, sea.buffer(8)])
    return laid_out(quarters(geography["byzantine"]), closed, geography["gardens"], build, turns=(CAPITAL, SHRUNKEN), rng=np.random.default_rng(seed))


def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return house(shape, start, end, rng) if quarter.lot == LOT else hall(shape, start, end, rng)


def house(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw = rng.random()
    if start < CAPITAL - 30:
        kind, height, shape = "house", rng.uniform(4, 7.5), courtyard(shape, 5.0) if throw < 0.5 else shape
    elif start < SHRUNKEN - 60:
        # Blocks of flats, houses of the rich around a court, and simpler ones.
        if throw < 0.3:
            kind, height = "insula", rng.uniform(10, 17)
        elif throw < 0.45:
            kind, height, shape = "domus", rng.uniform(6, 10), courtyard(shape, 6.5)
        else:
            kind, height = "byzantine", rng.uniform(6, 12)
    else:
        kind, height, shape = "byzantine", rng.uniform(4.5, 9.5), courtyard(shape, 5.5) if throw < 0.2 else shape
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.36)


def hall(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A hall of the palace, or a wing of rooms around a court."""
    shape = courtyard(shape, 9) if rng.random() < 0.6 else shape
    return roofed(Building(shape, "byzantine", rng.uniform(8, 15), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.36)
