"""The houses of Genoa that nobody knows one by one, so they are estimates (city/quarters.py).

The oppidum on Castello, Roman Genua and the small town of the bishops and the Franks are laid out by rule until the houses on
today's lots take over around 1000. So are the quarters that were torn down between 1890 and 1980, whose lanes new
streets replaced, and the villages along the coast and in the valleys, which the city took in in 1874 and 1926.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.genoa.modern import BLOCKS, COMMUNE, PAINTED, ROMAN, WEST
from atlas.derivations.naples.fabric import dry, part, villages

__all__ = ["FARMS", "dry", "early", "lost", "village", "villages"]

# Farms of the Ligurians and Romans, those of the Middle Ages, and the country houses of the 16th to the 20th century.
FARMS = (((-450, -50, 300, 550), 110, (9, 18)), ((900, 1200, 1400, 1600), 160, (8, 14)), ((1450, 1800, 1880, 1960), 420, (9, 18)))


def early(geography: dict, closed: BaseGeometry, seed: int = 205) -> list[Building]:
    """The oppidum, Roman Genua and the town after Rome."""
    return laid_out(quarters(geography["early"], lot=190), closed, [], _early, turns=(ROMAN, WEST), rng=np.random.default_rng(seed), lot=190, block=1500, lasts=(70, 200))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if start < -520:
        # Huts with yards between them.
        x, y = shape.centroid.coords[0]
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 6), rng.uniform(5, 9), rng.uniform(0, 180)))
        kind, height, pitch = "hut", rng.uniform(2.5, 3.4), 0.9
    elif ROMAN <= start < WEST:
        if rng.random() < 0.25:
            kind, height, shape = "domus", rng.uniform(5, 8), courtyard(shape, 5)
        else:
            kind, height, shape = "house", rng.uniform(3.5, 7), part(shape, rng)
        pitch = 0.4
    else:
        kind, height, shape, pitch = "house", rng.uniform(3, 6), part(shape, rng), 0.45
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def lost(geography: dict, closed: BaseGeometry, seed: int = 1892) -> list[Building]:
    """The quarters that new streets and squares replaced: narrow lots on lanes, six or seven floors high by the end."""
    rng = np.random.default_rng(seed)
    found = quarters(geography["lost"], lot=150)
    return [h for h in laid_out(found, closed, [], _lost, turns=(PAINTED,), rng=rng, lot=150, block=1300, gap=3.5, lasts=(130, 320)) if h.end - h.start >= 4]


def _lost(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "house" if start < COMMUNE else "genoese_stone" if start < PAINTED else "genoese"
    height = rng.uniform(4, 7) if kind == "house" else rng.uniform(8, 15) if kind == "genoese_stone" else rng.uniform(15, 23)
    building = Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000)))
    return roofed(building, 0.38) if rng.random() < 0.92 else building


def village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of a village by the sea or in a valley: painted and rather high, close to its neighbours."""
    kind = "house" if start < COMMUNE else "genoese_stone" if start < PAINTED else "genoese" if start < BLOCKS else "umbertine"
    height = rng.uniform(3, 6) if kind == "house" else rng.uniform(5, 9) if kind == "genoese_stone" else rng.uniform(7, 14)
    return roofed(Building(part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.38)
