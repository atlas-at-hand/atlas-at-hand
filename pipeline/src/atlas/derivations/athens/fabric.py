"""The houses of Athens and Piraeus before the 19th century. Nobody knows each of them, so they are estimates (city/quarters.py)."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters, streets

# The sack by the Persians, the Roman city, the small town after the Heruli and Slavs, the Ottoman one and the new capital.
PERSIANS, ROMAN, SHRUNKEN, OTTOMAN, CAPITAL = -479, -20, 600, 1456, 1834
# A house of the classical city stood on about so many square metres.
LOT = 235
# Farms of the classical plain, of the Middle Ages, and of the centuries before the city took the plain.
FARMS = (((-560, -300, -120, 560), 260, (13, 24)), ((900, 1200, 1204, 1453), 90, (10, 18)), ((1500, 1860, 1930, 1965), 300, (9, 18)))


def ancient(geography: dict, sea: BaseGeometry, walls: BaseGeometry, seed: int = 508) -> list[Building]:
    """Everything before today's lots. `sea` is the water before any land was won from it."""
    closed = shapely.union_all([streets(geography, until=1400), walls, sea.buffer(8)])
    found = quarters(geography["ancient"], LOT)
    turns = (PERSIANS, ROMAN, SHRUNKEN, OTTOMAN, CAPITAL)
    harbour = [q for q in found if q.name in ("Piraeus", "Akte")]
    town = [q for q in found if q not in harbour]
    rng = np.random.default_rng(seed)
    grid = blocks(geography["grid"], shapely.union_all([q.area for q in harbour]))
    return [
        *laid_out(town, closed, geography["gardens"], build, turns=turns, rng=rng, lot=LOT, block=2300),
        *laid_out(harbour, shapely.union_all([closed, grid]), [], build, turns=turns, rng=rng, lot=LOT, block=9000),
    ]


def blocks(spec: dict, area: BaseGeometry) -> BaseGeometry:
    """The straight streets between the blocks that Hippodamos laid out, as the ground they take."""
    x0, y0 = area.centroid.coords[0]
    a, reach = np.radians(spec["turn"]), np.hypot(area.bounds[2] - area.bounds[0], area.bounds[3] - area.bounds[1]) / 2
    along, across = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    out = []
    for ahead, aside, step in ((along, across, spec["block"][0]), (across, along, spec["block"][1])):
        for at in np.arange(-reach, reach, step):
            middle = np.array([x0, y0]) + aside * at
            out.append(shapely.LineString([middle - ahead * reach, middle + ahead * reach]).buffer(spec["width"] / 2, cap_style="flat"))
    return shapely.union_all(out).intersection(area)


def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, court = rng.random(), courtyard(shape, 4.2)
    if start < -620:
        # One room or two of mud brick, with yards between them.
        x, y = shape.centroid.coords[0]
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(5, 7), rng.uniform(7, 12), rng.uniform(0, 180)))
        kind, height = "hut", rng.uniform(2.6, 3.4)
    elif start < ROMAN:
        # Plain rooms around a court, some with an upper floor.
        kind, height, shape = "courtyard", rng.uniform(3.2, 4.2) if throw < 0.55 else rng.uniform(5.4, 6.6), court if throw < 0.85 else shape
    elif start < SHRUNKEN - 40:
        kind, height, shape = ("domus", rng.uniform(4.5, 8), court) if throw < 0.35 else ("courtyard", rng.uniform(3.4, 6.8), court if throw < 0.8 else shape)
    elif start < OTTOMAN - 40:
        kind, height, shape = "byzantine", rng.uniform(3.2, 6.5), court if throw < 0.3 else shape
    elif start < CAPITAL - 10:
        kind, height, shape = "plastered" if throw < 0.3 else "courtyard", rng.uniform(3.2, 6.6), court if throw > 0.6 else shape
    else:
        kind, height, shape = "neoclassical", rng.uniform(4, 8.5), court if throw < 0.2 else shape
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.34)
