"""The houses round Pompeii that nobody knows one by one, laid out by rule (city/quarters.py): what is not dug out of
Herculaneum, the villages of Oplontis and Stabiae, the pile village of Longola, and the farms of every age."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.pompeii.ancient import END

# Farms in groups: the years in which they began and in which they ended, how many, and the length of their sides. Nearly
# all of the Roman ones were buried in 79. The masserie of the last centuries stood among vines.
ROMAN = (((-280, -20, END, END + 1), 430, (13, 27)),)
LATER = (((120, 300, 440, 560), 70, (12, 22)), ((950, 1250, 1480, 1650), 150, (9, 16)), ((1640, 1830, 1890, 1968), 330, (11, 22)))


def early(geography: dict, closed: BaseGeometry, seed: int = 470) -> list[Building]:
    """The other ancient places, none of which outlived 79."""
    out = laid_out(quarters(geography["early"]), closed, [], _early, turns=(), rng=np.random.default_rng(seed), block=2600, lasts=(90, 200))
    for house in out:
        house.end = min(house.end, END)
    return [h for h in out if h.end - h.start >= 4]


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if quarter.name == "Longola" or start < -500:
        x, y = shape.centroid.coords[0]
        hut = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 6), rng.uniform(6, 10), rng.uniform(0, 180)))
        return roofed(Building(hut, "hut", rng.uniform(2.4, 3.3), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.85)
    large = shape.area > 220
    if large and len(shape.exterior.coords) == 5:
        shape = courtyard(shape, 5)
    kind, height = ("domus", rng.uniform(5, 7.5)) if large else ("insula", rng.uniform(6.5, 9)) if rng.random() < 0.3 else ("house", rng.uniform(3.6, 5.5))
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.32)


def countryside(sea: BaseGeometry, ancient: BaseGeometry, towns: BaseGeometry, cone: BaseGeometry) -> list[Building]:
    """Farms of the Roman country and of the centuries after 79. None stands on the cone of the volcano."""
    found = farms(sea, shapely.union_all([ancient, cone]), ROMAN, seed=77)
    for farm in found:
        farm.end = min(farm.end, END)
    return found + farms(sea, shapely.union_all([towns, ancient, cone]), LATER, seed=1631)
