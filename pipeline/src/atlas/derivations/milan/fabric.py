"""The houses of Milan that nobody knows one by one, so they are estimates (city/quarters.py): the village of the Insubres, the
villages around the city and the farms of the plain. As many stand in each century as are thought to have stood there."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.milan.modern import COMMUNE, CONQUEST, ITALY, SPAIN, TOWN
from atlas.derivations.naples.fabric import part, villages

__all__ = ["FARMS", "early", "village", "villages"]

# Roman farms, those of the Middle Ages, and the cascine of the plain, large farms around a yard.
FARMS = (((-60, 100, 350, 540), 170, (12, 24)), ((900, 1150, 1350, 1520), 170, (10, 18)), ((1450, 1750, 1900, 1965), 480, (16, 36)))


def early(geography: dict, closed: BaseGeometry, seed: int = 590) -> list[Building]:
    """Medhelanon and the Roman camp's successor, until the town of the late republic was laid out over them."""
    rng = np.random.default_rng(seed)
    return laid_out(quarters(geography["early"], lot=300), closed, [], _early, turns=(CONQUEST, TOWN), rng=rng, lot=300, block=2400, lasts=(40, 110))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if start < CONQUEST:
        # Houses of timber and clay under thatch, with yards between them.
        x, y = shape.centroid.coords[0]
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4.5, 7), rng.uniform(7, 13), rng.uniform(0, 180)))
        kind, height, pitch = "hut", rng.uniform(2.6, 3.6), 0.9
    else:
        kind, height, pitch, shape = "house", rng.uniform(3.2, 5.5), 0.4, part(shape, rng)
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of a village: low, of brick or plastered, and tiled."""
    kind = "house" if start < COMMUNE else "cotto" if start < SPAIN else "milanese" if start < ITALY else "umbertine"
    low, high = {"house": (3, 6), "cotto": (4, 7.5)}.get(kind, (5.5, 10))
    return roofed(Building(part(shape, rng), kind, rng.uniform(low, high), start, end, seed=int(rng.integers(1, 32000))), 0.38)
