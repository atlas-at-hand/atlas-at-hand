"""The houses of Syracuse that nobody knows one by one, so they are estimates (city/quarters.py).

The villages before the Greeks, the quarters of the ancient city on the mainland, which was empty from 878 until the 1880s,
and the villages around are laid out by rule, as many houses in each century as they are thought to have had.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.athens.fabric import blocks
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import laid_out, quarters, streets
from atlas.derivations.naples.fabric import part
from atlas.derivations.syracuse.modern import BYZANTINE, FOUNDED, ITALIAN, NORMAN, ROMAN, SPANISH

# The raid of the Franks, after which the quarters on the mainland shrink.
FRANKS = 280
LOT = 240
# The blocks of the ancient quarters, across and along, and the width of the streets between them: an estimate.
BLOCK, WIDTH = (39, 118), 3.6
# Farms of the Greek and Roman country, of the Middle Ages, and the masserie of the 16th to the 20th century.
FARMS = (((-640, -350, 300, 700), 230, (12, 24)), ((1000, 1250, 1350, 1650), 60, (10, 18)), ((1500, 1850, 1900, 1965), 240, (12, 28)))


def early(geography: dict, closed: BaseGeometry, seed: int = 733) -> list[Building]:
    """The villages before the Greeks and the ancient quarters. Those with a `grid` have straight streets that run that way."""
    ground = shapely.union_all([streets(geography, until=880), closed])
    grids = {e["name"]: e["grid"] for e in geography["early"] if "grid" in e}
    rng, out = np.random.default_rng(seed), []
    for quarter in quarters(geography["early"], lot=LOT):
        grid = quarter.name in grids
        lanes = blocks({"turn": grids[quarter.name], "block": BLOCK, "width": WIDTH}, quarter.area) if grid else shapely.Polygon()
        out += laid_out([quarter], shapely.union_all([ground, lanes]), geography["gardens"], _early, turns=(FOUNDED, ROMAN, FRANKS, BYZANTINE), rng=rng,
                        lot=LOT, block=9000 if grid else 2600, lasts=(170, 420))
    return out


def _early(quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw = rng.random()
    x, y = shape.centroid.coords[0]
    if start < -4000:
        # The long houses of posts at Stentinello.
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 5.5), rng.uniform(6, 9), rng.uniform(0, 180)))
        kind, height, pitch = "hut", rng.uniform(2.6, 3.4), 0.9
    elif start < FOUNDED - 20:
        # Round huts of the Bronze Age, and rooms with corners among them later on.
        if throw < 0.75 or start < -1300:
            shape = shapely.geometry.polygon.orient(shapely.Point(x, y).buffer(rng.uniform(2.6, 3.8), quad_segs=2))
        else:
            shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(5, 7), rng.uniform(8, 13), rng.uniform(0, 180)))
        kind, height, pitch = "hut", rng.uniform(2.4, 3.2), 0.9
    elif start < ROMAN:
        kind, height, pitch = "courtyard", rng.uniform(3.2, 4.4) if throw < 0.6 else rng.uniform(5.4, 6.8), 0.4
        shape = courtyard(shape, 4.2) if rng.random() < 0.8 else shape
    elif start < BYZANTINE:
        kind, height, pitch = ("domus", rng.uniform(4.5, 7.5), 0.4) if throw < 0.35 else ("courtyard", rng.uniform(3.4, 6.4), 0.4)
        shape = courtyard(shape, 4.4) if rng.random() < 0.7 else shape
    else:
        kind, height, pitch = "byzantine", rng.uniform(3.2, 6), 0.4
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def village(quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "byzantine" if start < NORMAN else "medieval" if start < SPANISH else "tuscan" if start < ITALIAN else "umbertine"
    height = rng.uniform(3, 5) if start < 1700 else rng.uniform(3.6, 8)
    building = Building(part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000)))
    return roofed(building, 0.4) if rng.random() < 0.7 else building
