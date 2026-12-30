"""The houses of Barcelona before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Inside the medieval walls lots lie between today's streets, which keep most of the lanes of the Middle Ages, except where streets
such as the Via Laietana were cut through later (madrid/fabric.py). Barcino had houses around courts, shops and workshops. The
medieval town was of stone, one to three floors high. From the 18th century on owners built upwards, until the houses had five
floors by the time the walls fell. The part of the Ribera under the Citadel, the huts of the Laietani and the shanty towns of the 20th
century are laid out by rule.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.madrid.fabric import lanes, outward
from atlas.derivations.naples.fabric import part
from atlas.importers.osm import Feature

# The second Roman wall, the end of Rome's rule, the wall of 1285, the siege of 1714, and the first steam mill: houses changed with each.
TURNS = (280, 476, 1285, 1714, 1833)
# Farms of the Laietani, Roman villas, the masies of the Middle Ages, and the farms and summer houses of the 17th to the 20th century.
FARMS = (((-590, -300, -60, 20), 110, (6, 11)), ((-20, 80, 300, 480), 120, (16, 30)), ((1000, 1300, 1500, 1750), 260, (10, 18)), ((1450, 1800, 1890, 1965), 330, (12, 22)))
TILES = 0.42


def plaster(rng: np.random.Generator) -> str:
    """Plain plastered houses in cream, ochre and yellow, whose flat roofs are terraces of clay tiles. The kind "plastered" has zinc roofs."""
    return "tuscan" if rng.random() < 0.65 else "biedermeier"


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if style == "hut":
        x, y = shape.centroid.coords[0]
        body = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 6), rng.uniform(5, 9), rng.uniform(0, 180)))
        return roofed(Building(body, "hut", rng.uniform(2.4, 3.2), start, end, seed=seed), 0.5)
    if style == "shanty":
        # One room of brick, boards and sheet metal, whitewashed where its people could.
        body = shape if throw < 0.4 else part(shape, rng)
        return Building(body, "whitewashed" if throw < 0.55 else "adobe" if throw < 0.8 else "dusty", rng.uniform(2.1, 2.9), start, end, seed=seed)
    if style == "barri":
        # The Barceloneta: a ground floor and one above it by the plan of 1753, and higher houses in the course of the 19th century.
        building = Building(shape, plaster(rng), rng.uniform(6, 7) if start < 1833 else rng.uniform(9, 13.5), start, end, seed=seed)
        return roofed(building, TILES) if throw < 0.7 and start < 1833 else building
    if start < 476:
        if throw < 0.3:
            return roofed(Building(courtyard(shape, 5), "domus", rng.uniform(4.5, 8), start, end, seed=seed), TILES)
        if throw < 0.45 and style == "roman" and start > 60:
            return roofed(Building(shape, "insula", rng.uniform(8, 11), start, end, seed=seed), TILES)
        return roofed(Building(part(shape, rng) if throw > 0.8 else shape, "house", rng.uniform(3.6, 6.5), start, end, seed=seed), TILES)
    if start < 1000:
        return roofed(Building(part(shape, rng), "house", rng.uniform(3, 5.5), start, end, seed=seed), TILES)
    outer = style == "raval"
    if start < 1270:
        body = part(shape, rng) if outer or throw < 0.4 else shape
        return roofed(Building(body, "medieval", rng.uniform(4, 8), start, end, seed=seed), TILES)
    if start < 1714:
        tall = rng.uniform(4.5, 8) if outer else rng.uniform(7, 12.5)
        body = courtyard(shape, rng.uniform(5, 7)) if not outer and throw < 0.3 else part(shape, rng) if throw > (0.5 if outer else 0.85) else shape
        return roofed(Building(body, "house" if rng.random() < 0.3 else "medieval", tall, start, end, seed=seed), TILES)
    if start < 1833:
        tall = rng.uniform(9, 14.5) if not outer else rng.uniform(8, 13)
        building = Building(shape, plaster(rng), tall, start, end, seed=seed)
        return roofed(building, TILES) if throw < 0.4 else building
    return Building(shape, plaster(rng) if throw < 0.7 else "umbertine", rng.uniform(15, 20), start, end, seed=seed)


def _laid(entries: list[dict], closed: BaseGeometry, seed: int, *, lot: float, block: float, ranks=None, gap: float | None = None, lasts=(130, 300)) -> list[Building]:
    styles = {entry["name"]: entry["style"] for entry in entries}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    made = laid_out(quarters(entries, lot=lot), closed, [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=lot, block=block, lasts=lasts, ranks=ranks, gap=gap)
    return [b for b in made if b.end - b.start >= 4]


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, cut: BaseGeometry, seed: int = 1285) -> list[Building]:
    """The quarters inside the walls, on lots between the lanes. `closed` is ground without houses in every age, and `cut` the streets
    opened later."""
    entries = geography["towns"]
    found = quarters(entries, lot=260)
    ground = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]), cut)])
    return _laid(entries, ground, seed, lot=260, block=2000, ranks=outward(geography, found))


def lost(geography: dict, closed: BaseGeometry, seed: int = 1716) -> list[Building]:
    """The Ribera under the Citadel, huts of the Laietani, Baetulo and the shanty towns, with lanes of their own."""
    out = []
    for i, entry in enumerate(geography["lost"]):
        small = entry["style"] == "shanty"
        out += _laid([entry], closed, seed + i, lot=entry["lot"], block=260 if small else 1500, gap=2.2 if small else 4.0, lasts=(12, 40) if small else (110, 260))
    return out


def village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of a village on the plain: stone under tiles, and from the 19th century on in rows along the street, plastered."""
    kind = "medieval" if start < 1650 else plaster(rng) if start < 1890 else "umbertine"
    height = rng.uniform(3.2, 6) if start < 1650 else rng.uniform(4, 8.5) if start < 1850 else rng.uniform(7, 12)
    return roofed(Building(part(shape, rng) if start < 1850 else shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), TILES)
