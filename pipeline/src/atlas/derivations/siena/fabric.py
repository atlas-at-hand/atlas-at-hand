"""The houses of Siena that nobody knows one by one, so they are estimates (city/quarters.py).

The Etruscan settlements on the two hills, the quarters that emptied after the plague of 1348 and are gardens today, and
the villages around the city are laid out by rule, as many in each century as they are thought to have had.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import Quarter, laid_out, quarters, streets
from atlas.derivations.naples.fabric import part, villages
from atlas.derivations.siena.modern import BRICK, COLONY, TOWERS

__all__ = ["FARMS", "early", "emptied", "village", "villages"]

# Farms of the Etruscans and Romans, those of the Middle Ages, and the case coloniche of the sharecroppers.
FARMS = (((-450, -50, 300, 550), 130, (11, 22)), ((950, 1200, 1340, 1500), 150, (9, 16)), ((1350, 1700, 1900, 1965), 380, (11, 22)))


def early(geography: dict, closed: BaseGeometry, seed: int = 650) -> list[Building]:
    """The Etruscan settlements, until the colony lays out its streets."""
    ground = shapely.union_all([streets(geography, until=COLONY), closed])
    return laid_out(quarters(geography["early"], lot=240), ground, [], _early, turns=(COLONY,), rng=np.random.default_rng(seed), lot=240, block=2000, lasts=(50, 160))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if start < -520:
        # Huts with yards between them.
        x, y = shape.centroid.coords[0]
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 6.5), rng.uniform(6, 10), rng.uniform(0, 180)))
        kind, height, pitch = "hut", rng.uniform(2.5, 3.4), 0.9
    else:
        kind, height, shape, pitch = "house", rng.uniform(3.0, 4.8), part(shape, rng), 0.4
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def emptied(geography: dict, closed: BaseGeometry, seed: int = 1348) -> list[Building]:
    """Rows of houses inside the last walls and at the gates that were lived in before the plague and are gardens now."""
    rng = np.random.default_rng(seed)
    return laid_out(quarters(geography["emptied"], lot=150), closed, [], _emptied, turns=(BRICK,), rng=rng, lot=150, block=1300, lasts=(90, 260))


def _emptied(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "house" if start < TOWERS else "medieval" if start < BRICK else "senese"
    height = rng.uniform(3.5, 6) if kind == "house" else rng.uniform(5.5, 10)
    # The ground cover knows no end for houses this late, so theirs stays the grass that it is again after them.
    return roofed(Building(part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.38)


def village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of a village: low and tiled, a few of them towers of landlords."""
    if 1500 > start > 1000 and rng.random() < 0.03:
        return Building(part(shape, rng), "tower", rng.uniform(12, 19), start, end, seed=int(rng.integers(1, 32000)))
    kind = "house" if start < TOWERS else "medieval" if start < 1350 else "senese" if start < 1880 else "umbertine"
    height = rng.uniform(3, 6) if kind == "house" else rng.uniform(5, 8) if kind == "medieval" else rng.uniform(5.5, 9.5)
    return roofed(Building(part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.38)
