"""The houses of Oxford before today's.

Until about 920 the few houses by the ford and on the gravel are laid out by rule (city/quarters.py). From then on houses stand
along today's streets, as those of the walled town are still the ones of the burh, in the share that each part of the town is
thought to have had (cologne/fabric.py): it rises to the 13th century, falls with the Black Death, and rises again from
about 1580. `early` and `districts` in content/oxford/geography.yaml hold the shares. Fires and wars end houses
(warsaw/war.py), and so do today's houses that take their ground.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.cologne.fabric import quarters
from atlas.derivations.london.fabric import part
from atlas.derivations.moscow.fabric import on_land
from atlas.derivations.moscow.waters import Dry


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 727) -> list[Building]:
    """The settlement at the ford before the town was laid out."""
    ground = shapely.union_all([streets(geography, until=880), closed])
    return on_land(laid_out(quarters(geography["early"]), ground, geography["gardens"], _early, turns=(), rng=np.random.default_rng(seed), lot=700, block=6000, lasts=(50, 110)), dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return roofed(Building(part(part(shape, rng), rng), "hut", rng.uniform(2.2, 3.2), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.0)


def house(shape: shapely.Polygon, start: int, end: int, old: bool, rng: np.random.Generator) -> Building:
    """A house along a street of today, in the `old` town or in a suburb among gardens: wattle and thatch, then timber frames, and stone, plaster and brick from the 17th century on."""
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if start < 1100:
        return roofed(Building(part(shape, rng), "hut" if throw < 0.35 else "danish_thatched", rng.uniform(2.6, 4), start, end, seed=seed, paved=old), 1.0)
    if start < 1580:
        # Stone was for the rich, and for cellars.
        if throw < (0.18 if old else 0.08):
            return roofed(Building(shape, "cotswold", rng.uniform(5.5, 8), start, end, seed=seed, paved=old), 1.0)
        if throw < (0.52 if start < 1350 else 0.32):
            return roofed(Building(part(shape, rng), "danish_thatched", rng.uniform(3, 5), start, end, seed=seed, paved=old), 1.0)
        return roofed(Building(shape, "timbered", rng.uniform(4.5, 7.5) if start < 1350 else rng.uniform(5.5, 8.5), start, end, seed=seed, paved=old), 1.05)
    if start < 1740:
        kind = "timbered" if throw < 0.4 else "plastered" if throw < 0.72 else "cotswold"
        return roofed(Building(shape, kind, rng.uniform(6.5, 9.5) if old else rng.uniform(4.6, 6.5), start, end, seed=seed, paved=old), 1.0)
    if start < 1845:
        return roofed(Building(shape, "georgian" if throw < 0.6 else "plastered" if throw < 0.8 else "cotswold", rng.uniform(8, 11) if old else rng.uniform(5, 6.5), start, end, seed=seed), 0.75)
    return roofed(Building(shape, "victorian" if throw < 0.6 else "redbrick", rng.uniform(8.5, 12) if old else rng.uniform(5.2, 6.5), start, end, seed=seed), 0.75)


def village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A cottage or a farmhouse: clay and thatch, and from the 17th century stone under thatch or stone slates."""
    stone = start >= 1600 and rng.random() < 0.7
    return roofed(Building(part(shape, rng), "cotswold" if stone else "danish_thatched", rng.uniform(2.8, 5) if stone else rng.uniform(2.4, 3.6), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.95)
