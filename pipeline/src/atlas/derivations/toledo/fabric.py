"""The houses of Toledo before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Lots lie between today's streets, since the lanes of the rock keep the lines of the Islamic and medieval town. The
Carpetani built small houses of stone and adobe; Roman and Visigothic Toletum had houses around courts on the rock and
in the Vega below it; Tulaytula and the Christian town houses of brick, rubble and rammed earth around a patio, under
tiles, of one or two floors and later of three. Madrid's fabric.py makes the villages, the farms, and the houses outside
the old town that stood where a house of today stands. The houses around the Alcázar end in ruins in the siege of 1936.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.trees import scatter
from atlas.derivations.madrid.fabric import _smaller, lanes, outward, ruins
from atlas.importers.osm import Feature

# Rome, the Visigoths, the conquests of 711 and 1085, the court's leaving: houses changed with each.
TURNS = (-190, 450, 711, 1085, 1561, 1800)
TILES = 0.55
# The siege of the Alcázar, from 21 July to 27 September 1936.
SIEGE = 1936


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if start < -190:
        # Small houses of the Carpetani on stone footings, with walls of adobe and roofs of thatch or earth.
        return roofed(Building(_smaller(shape, rng), "adobe", rng.uniform(2.8, 3.6), start, end, seed=seed, paved=False), 0.5)
    if start < 450:
        # Houses around a court, and in the Vega the larger houses and villas of the late empire.
        tall = rng.uniform(4.5, 7.5) if style != "vega" else rng.uniform(4, 6)
        body = courtyard(shape, rng.uniform(4, 6)) if throw < 0.6 else _smaller(shape, rng)
        return roofed(Building(body, "domus", tall, start, end, seed=seed), TILES)
    if start < 711:
        # Stone and brick around courts, lower and plainer than the Roman houses, some reusing their walls.
        body = courtyard(shape, rng.uniform(4, 5.5)) if throw < 0.5 else _smaller(shape, rng)
        return roofed(Building(body, "rammed" if throw < 0.7 else "domus", rng.uniform(3.6, 6), start, end, seed=seed), TILES)
    if start < 1085:
        # Houses closed to the lane around a patio, of rammed earth, brick and rubble.
        body = courtyard(shape, rng.uniform(3.5, 5)) if throw < 0.7 else _smaller(shape, rng)
        return roofed(Building(body, "courtyard", rng.uniform(3.8, 6.5), start, end, seed=seed), TILES)
    if start < 1561:
        # The same houses around their patios, in Toledan brick and rubble, of one or two floors.
        tall = rng.uniform(4.5, 8) if style != "arrabal" else rng.uniform(3.8, 6.5)
        body = courtyard(shape, rng.uniform(4, 6)) if throw < 0.55 else shape if throw < 0.8 else _smaller(shape, rng)
        return roofed(Building(body, "courtyard" if rng.random() < 0.6 else "medieval", tall, start, end, seed=seed), TILES)
    if start < 1800:
        tall = rng.uniform(6.5, 10.5)
        body = courtyard(shape, rng.uniform(5, 7)) if throw < 0.55 else shape
        return roofed(Building(body, "plastered" if rng.random() < 0.55 else "courtyard", tall, start, end, seed=seed), TILES)
    tall = rng.uniform(8, 12.5)
    return roofed(Building(courtyard(shape, rng.uniform(5, 7)) if throw < 0.5 else shape, "plastered", tall, start, end, seed=seed), TILES)


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1085) -> list[Building]:
    """Every quarter of the geography. `closed` is ground without houses in every age."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=260)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]), shapely.Polygon())])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    made = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=260, block=2200, lasts=(120, 300),
                    ranks=outward(geography, found))
    return [b for b in made if b.end - b.start >= 4]


def siege(old: list[Building], area: BaseGeometry, seed: int = 1936) -> list[Building]:
    """The houses around the Alcázar that stood in 1936 end in the siege, and their walls stand broken until the ground
    was cleared or built again."""
    rng = np.random.default_rng(seed)
    shapely.prepare(area)
    out = []
    for b in old:
        if b.start < SIEGE < b.end and area.contains(b.shape.centroid):
            rebuilt, b.end = b.end, SIEGE
            out.extend(ruins(b, SIEGE, min(rebuilt, SIEGE + 15), rng))
        out.append(b)
    return out


def cigarrales(entries: list[dict], seed: int = 1600) -> list[Building]:
    """The country houses in the orchards of the hills south of the gorge, from the 16th century on: a plastered house
    with a tiled roof, some with a small tower."""
    rng = np.random.default_rng(seed)
    out = []
    for entry in entries:
        area = place.area(entry["area"])
        for x, y in scatter(area, entry["count"], rng):
            start = int(rng.integers(place.year(entry["from"]), place.year(entry["from"]) + 150))
            shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(10, 18), rng.uniform(8, 13), rng.uniform(0, 90)))
            out.append(roofed(Building(shape, "plastered", rng.uniform(5.5, 8), start, place.NOW, seed=int(rng.integers(1, 32000))), TILES))
    return out
