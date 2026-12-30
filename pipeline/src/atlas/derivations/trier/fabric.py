"""The houses of Trier before today's.

Until the 10th century they are laid out by rule (city/quarters.py), with the share of their lots that were built on in each
year: farms of the Treveri, the Roman town on its grid of streets with the potters' quarter and the village across the
bridge, and the hamlets of the early Middle Ages between the ruins. From then on houses stand along today's streets in the
share that each part of the city is thought to have had (cologne/fabric.py), so that the vineyards and gardens inside the
medieval wall fill up only in the 19th century. `early` and `districts` in content/trier/geography.yaml hold the shares.
Raids, sieges and the war end houses (warsaw/war.py), and so do today's houses that take their ground.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.cologne.fabric import TENEMENTS, quarters
from atlas.derivations.london.fabric import part
from atlas.derivations.moscow.fabric import on_land
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.warsaw.war import War

# Houses changed with the raid of about 275 and with the end of Roman rule.
TURNS = (275, 450)
TOWN = ("The first town", "The blocks along the Mosel", "The outer blocks")
# Before this year the town's houses were of timber and clay.
STONE = 70
# After this year people lived in what the Romans had left, and built in timber beside it.
ROMAN_END = 450


def early(geography: dict, closed: BaseGeometry, dry: Dry, war: War, seed: int = 16) -> list[Building]:
    """The farms, the Roman town and the hamlets before houses line today's streets."""
    rng = np.random.default_rng(seed)
    ground = shapely.union_all([streets(geography, until=500), closed])
    houses = laid_out(quarters(geography["early"]), ground, geography["gardens"], _early, turns=TURNS, rng=rng, lot=420, block=5200, lasts=(90, 220))
    out = []
    for b in houses:
        b.end = next(iter(war.spans(b.shape.centroid, b.start, b.end, rng)))[1]
        if b.end - b.start >= 4:
            out.append(b)
    return on_land(out, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start >= ROMAN_END - 30:
        if start < 700 and rng.random() < 0.35:
            # Rooms of Roman houses still lived in.
            return roofed(Building(part(shape, rng), "house", rng.uniform(3.2, 5.0), start, end, seed=seed, paved=False), 0.42)
        return roofed(Building(part(shape, rng), "timbered" if start >= 750 and rng.random() < 0.4 else "danish_thatched", rng.uniform(2.6, 4.0), start, end, seed=seed, paved=False), 0.95)
    if quarter.name not in TOWN and start < 40 or quarter.name == "Farms of the Treveri":
        return roofed(Building(part(shape, rng), "danish_thatched", rng.uniform(2.6, 3.8), start, end, seed=seed, paved=False), 0.9)
    if quarter.name in TOWN and start < STONE:
        return roofed(Building(part(shape, rng), "house", rng.uniform(3.2, 5.0), start, end, seed=seed), 0.45)
    if quarter.name in TOWN and shape.area > 380 and rng.random() < 0.6:
        # Houses around courts on whole lots, and narrower ones with shops at the street, under red tiles.
        return roofed(Building(courtyard(shape, rng.uniform(5.5, 7.5)), "domus", rng.uniform(4.5, 7.5), start, end, seed=seed), 0.42)
    if quarter.name in TOWN:
        return roofed(Building(shape, "house", rng.uniform(4.5, 7.5), start, end, seed=seed), 0.42)
    # Strip houses along the roads out of the town, with the potters' kilns behind.
    return roofed(Building(part(shape, rng), "house", rng.uniform(3.4, 5.0), start, end, seed=seed), 0.45)


def house(shape: shapely.Polygon, start: int, end: int, old: bool, rng: np.random.Generator) -> Building:
    """A house along a street of today: timber first, and stone and plaster under steep slate roofs since the late Middle Ages."""
    seed = int(rng.integers(1, 32000))
    throw = rng.random()
    if start < 1200:
        # Timber and clay, and here and there a tower of stone that a rich family lived in.
        if old and throw < 0.05:
            return roofed(Building(shape, "medieval", rng.uniform(9, 14), start, end, seed=seed), 0.9)
        return roofed(Building(part(shape, rng), "timbered" if throw < 0.6 else "danish_thatched", rng.uniform(3, 5.5), start, end, seed=seed, paved=old), 1.0)
    if start < 1560:
        if old and throw < 0.3:
            return roofed(Building(shape, "medieval", rng.uniform(7.5, 11.5), start, end, seed=seed), 1.0)
        return roofed(Building(shape, "timbered", rng.uniform(6, 10) if old else rng.uniform(3.2, 5.5), start, end, seed=seed), 1.0)
    if start < 1790:
        return roofed(Building(shape, "plastered" if throw < 0.7 else "timbered", rng.uniform(6.5, 11) if old else rng.uniform(3.6, 6), start, end, seed=seed), 0.95)
    if start < TENEMENTS:
        return roofed(Building(shape, "biedermeier", rng.uniform(8, 12) if old else rng.uniform(5.5, 8.5), start, end, seed=seed), 0.6)
    if start < 1919:
        return roofed(Building(shape, "gruenderzeit", rng.uniform(11, 16) if old else rng.uniform(9, 14.5), start, end, seed=seed), 0.45)
    return roofed(Building(shape, "gemeindebau", rng.uniform(9, 13), start, end, seed=seed), 0.5)


def village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A farmhouse: timber and clay under thatch, and from the 18th century plastered stone, with house and barn under one roof."""
    kind = "timbered" if start >= 1300 and rng.random() < 0.6 else "danish_thatched"
    if start >= 1700:
        kind = "plastered" if rng.random() < 0.8 else "timbered"
    return roofed(Building(part(shape, rng), kind, rng.uniform(3.2, 5.4), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.85)
