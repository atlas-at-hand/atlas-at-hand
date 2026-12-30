"""The houses of Ravenna and Classe that nobody knows one by one, so they are estimates (city/quarters.py): the village on
piles, the port town of Classe, the suburb of Caesarea between the two, the villages of the plain and its farms."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.naples.fabric import part, villages
from atlas.derivations.ravenna.modern import BRICK, EXARCHS, ITALY, PLASTER, ROMAN

__all__ = ["FARMS", "early", "village", "villages"]

# Farms of the Roman land lots, those of the abbeys, and the houses of the sharecroppers and of the drained land.
FARMS = (((-120, 100, 350, 560), 190, (12, 22)), ((950, 1200, 1400, 1600), 130, (9, 15)), ((1500, 1800, 1900, 1965), 520, (10, 20)))


def early(geography: dict, closed: BaseGeometry, seed: int = 402) -> list[Building]:
    return laid_out(quarters(geography["early"], lot=240), closed, [], _early, turns=(ROMAN,), rng=np.random.default_rng(seed), lot=240, block=1900, gap=5, lasts=(60, 170))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if start < ROMAN:
        # Houses of timber and clay on piles over the lagoon.
        x, y = shape.centroid.coords[0]
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4.5, 6.5), rng.uniform(7, 11), rng.uniform(-12, 12) + rng.choice([20, 110])))
        kind, height, pitch = "hut", rng.uniform(2.6, 3.5), 0.9
    elif start < EXARCHS and rng.random() < 0.22:
        kind, height, pitch, shape = "domus", rng.uniform(4.5, 7), 0.4, courtyard(shape, 5)
    else:
        kind, height, pitch, shape = "house", rng.uniform(3.2, 6), 0.4, part(shape, rng)
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of a village: low, of brick or plastered, and tiled."""
    kind = "house" if start < BRICK else "cotto" if start < PLASTER else "milanese" if start < ITALY else "umbertine"
    low, high = {"house": (3, 5), "cotto": (3.5, 6)}.get(kind, (4.5, 8))
    return roofed(Building(part(shape, rng), kind, rng.uniform(low, high), start, end, seed=int(rng.integers(1, 32000))), 0.38)
