"""The houses of Dublin before today's.

From the Norse town on they stand in rows along today's streets, from the year the town reached a place (london/fabric.py),
as most of the streets of the old city and of the Georgian quarters still run where they did. Before the Norse returned in
917, Áth Cliath by the ford, the monastery of Dubhlinn and the camp of 841 are laid out by rule (city/quarters.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.london import fabric
from atlas.derivations.dublin.waters import Ages
from atlas.importers.osm import Feature

# The Norse were driven out in 902 and came back in 917.
TURNS = (902,)
# The rows of today's streets take the town's outlines up to this year. Later quarters still stand as they were built.
ROWS = 1914


def early(geography: dict, closed: BaseGeometry, seed: int = 841) -> list[Building]:
    """Áth Cliath, the monastery of Dubhlinn and the longphort."""
    return laid_out(quarters(geography["early"], lot=220), closed, [], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=220, block=2400, lasts=(30, 80))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Houses of posts and wattle with a low roof of thatch, most of them a single room.
    kind, height = ("hut", rng.uniform(2.6, 3.8)) if rng.random() < 0.85 else ("timbered", rng.uniform(3.5, 5))
    return roofed(Building(fabric.part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000))), 1.0)


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, shore: Ages) -> list[Building]:
    """Rows along today's streets, each house after the ground it stands on was won from the water."""
    rows = {**geography, "growth": [g for g in geography["growth"] if place.year(g["year"]) <= ROWS]}
    return dry(fabric.lined(features, rows, closed, green, seed=1170), shore)


def dry(houses: list[Building], shore: Ages) -> list[Building]:
    """Houses by rule only after their ground was land."""
    for house in houses:
        if (won := shore.land_since(house.shape.centroid)) is not None:
            house.start = max(house.start, won + 2)
    return [h for h in houses if h.end - h.start >= 4]
