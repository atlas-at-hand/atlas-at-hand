"""The houses of Florence that nobody knows one by one, so they are estimates (city/quarters.py).

The village at the ford, Faesulae on its hill, the quarter of the Old Market that was cleared from 1885 with the Roman,
medieval and later houses on its lots, and the villages around the city are laid out by rule, as many in each century as
they are thought to have had.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters, streets
from atlas.derivations.florence.modern import CLEARED, COLONY, CUT, DUKES, LOMBARDS, TOWERS, TOWN, towered
from atlas.derivations.naples.fabric import part, villages

__all__ = ["FARMS", "early", "lost", "village", "villages"]

# Farms of the Etruscans and Romans, those of the early Middle Ages, and the case coloniche and villas of the sharecroppers.
FARMS = (((-450, -50, 300, 550), 150, (11, 22)), ((850, 1150, 1330, 1500), 120, (9, 16)), ((1350, 1750, 1900, 1965), 420, (11, 22)))


def early(geography: dict, closed: BaseGeometry, seed: int = 59) -> list[Building]:
    """The village at the ford and Faesulae."""
    ground = shapely.union_all([streets(geography, until=1000), closed])
    return laid_out(quarters(geography["early"], lot=260), ground, geography["gardens"], _early, turns=(COLONY, LOMBARDS, TOWN), rng=np.random.default_rng(seed),
                    lot=260, block=2200, lasts=(60, 200))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if start < -650:
        # Huts of the Villanovans, with yards between them.
        x, y = shape.centroid.coords[0]
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 6.5), rng.uniform(6, 10), rng.uniform(0, 180)))
        kind, height, pitch = "hut", rng.uniform(2.5, 3.4), 0.9
    else:
        kind, height, shape = _of(start, shape, rng)
        pitch = 0.4
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def _of(start: int, shape: shapely.Polygon, rng: np.random.Generator) -> tuple[str, float, shapely.Polygon]:
    """What a house of a year was like: its kind, height and shape."""
    throw = rng.random()
    if start < COLONY:
        return "house", rng.uniform(3.2, 5.5), shape
    if start < LOMBARDS:
        if throw < 0.3:
            return "domus", rng.uniform(5, 7.5), courtyard(shape, 4)
        return ("insula", rng.uniform(8, 12), shape) if throw < 0.45 else ("house", rng.uniform(4, 7), shape)
    if start < TOWERS:
        return "house", rng.uniform(3.2, 6.5), part(shape, rng)
    if start < DUKES:
        return "medieval", rng.uniform(8, 15), shape
    return "tuscan", rng.uniform(12, 18), shape


def lost(geography: dict, closed: BaseGeometry, seed: int = 1885) -> list[Building]:
    """The quarter of the Old Market until it was cleared: small lots on crooked lanes, with a tower on many of them until 1250."""
    rng = np.random.default_rng(seed)
    found = [Quarter(q["name"], place.area(q["area"]).difference(closed), np.array([place.year(y) for y, _ in q["levels"]]), np.array([s for _, s in q["levels"]], float), 150)
             for q in geography["lost"]]
    whole = laid_out(found, shapely.Polygon(), [], _lost, turns=(LOMBARDS, TOWERS, DUKES), rng=rng, lot=150, block=1500, lasts=(110, 280))
    out: list[Building] = []
    for house in whole:
        house.end = min(house.end, CLEARED + int(rng.integers(0, 7)))
        if house.end - house.start >= 4:
            out += towered(house, rng, 0.1)
    return out


def _lost(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind, height, shape = _of(start, shape, rng)
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.38)


def village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of a village: low and tiled, a few of them towers of landlords."""
    if CUT > start > 1000 and rng.random() < 0.03:
        return Building(part(shape, rng), "tower", rng.uniform(13, 20), start, end, seed=int(rng.integers(1, 32000)))
    kind = "house" if start < TOWERS else "medieval" if start < 1550 else "tuscan" if start < 1880 else "umbertine"
    height = rng.uniform(3, 6) if kind == "house" else rng.uniform(5, 8) if kind == "medieval" else rng.uniform(6, 10.5)
    return roofed(Building(part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.38)
