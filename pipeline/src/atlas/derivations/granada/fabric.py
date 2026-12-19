"""The houses of Granada before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Inside the walls the lots lie between today's streets, whose crooked lines in the Albaicín and the old centre are mostly
those of the Islamic town. Iliberri's houses were small rooms of adobe on stone footings under flat roofs of earth;
Florentia's of stone and brick around an atrium under red tiles; the Islamic town's of rammed earth and brick,
limewashed, around a patio under tiles; the Castilian town kept those houses and built more of the same, two or three
floors high by the 19th century. The medina grew from the Zirid citadel down to the Darro and onto the plain (`outward`
in madrid/fabric.py). Madinat Ilbira emptied after 1013. The houses in the way of the Gran Vía came down from 1895.
Outside the walls a house of today that came long after the city reached its place had one before it (`before`, as in
Córdoba). Around the city stand Roman villas and the farmsteads (alquerías, later cortijos) of the Vega.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.madrid import fabric as madrid
from atlas.importers.osm import Feature

# The Arab conquest, the Zirid city, the Nasrid kingdom, the conquest, the Moriscos' deportation and the 19th century:
# houses changed with each.
TURNS = (713, 1013, 1238, 1492, 1570, 1850)
TILES = 0.5
# The Gran Vía de Colón was cut through the medina from this year.
GRAN_VIA = 1895


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if style == "cave":
        # Only the whitewashed front of a cave and a room or two built before it.
        return Building(madrid._smaller(shape, rng), "whitewashed", rng.uniform(2.6, 3.6), start, end, seed=seed)
    if start < -200:
        # Small rooms of adobe on stone footings, under flat roofs of earth.
        return Building(madrid._smaller(shape, rng), "adobe", rng.uniform(2.6, 3.6), start, end, seed=seed)
    if start < 400:
        # Houses of stone and brick around an atrium, under red tiles.
        body = courtyard(shape, rng.uniform(4.5, 6)) if throw < 0.6 else madrid._smaller(shape, rng)
        return roofed(Building(body, "domus", rng.uniform(4.5, 6.5), start, end, seed=seed), 0.4)
    if start < 713:
        # The late Roman and Visigothic town: smaller houses of reused stone, rubble and earth.
        return roofed(Building(madrid._smaller(shape, rng) if throw < 0.6 else shape, "rammed", rng.uniform(3.4, 5.0), start, end, seed=seed), 0.45)
    if start < 1492:
        # Houses of rammed earth and brick around a patio, limewashed or bare, under tiles; the palace city's a little higher.
        tall = rng.uniform(4.5, 7.5) if style == "alhambra" else rng.uniform(3.6, 6.5)
        body = courtyard(shape, rng.uniform(3.5, 5)) if throw < 0.7 else madrid._smaller(shape, rng)
        kind = "whitewashed" if rng.random() < (0.6 if style in ("medina", "hill", "alhambra") else 0.4) else "courtyard"
        return roofed(Building(body, kind, tall, start, end, seed=seed), 0.45)
    if start < 1850:
        tall = rng.uniform(5, 9)
        body = courtyard(shape, rng.uniform(4, 6)) if throw < 0.65 else shape
        return roofed(Building(body, "whitewashed" if rng.random() < 0.75 else "plastered", tall, start, end, seed=seed), TILES)
    tall = rng.uniform(7.5, 12)
    return roofed(Building(courtyard(shape, rng.uniform(5, 7)) if throw < 0.55 else shape, "whitewashed" if rng.random() < 0.55 else "plastered", tall, start, end, seed=seed), TILES)


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, walled: BaseGeometry, seed: int = 1238) -> list[Building]:
    """Every quarter of the geography. `closed` is ground without houses in every age; inside `walled` today's lanes stay open."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=280)
    closed = shapely.union_all([closed, madrid.lanes(features, walled, shapely.Polygon())])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    made = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=280, block=2400, lasts=(140, 320),
                    ranks=madrid.outward(geography, found))
    return [b for b in made if b.end - b.start >= 4]


def gran_via(geography: dict) -> BaseGeometry:
    """The ground that the Gran Vía de Colón took."""
    avenue = next(s for s in geography["streets"] if s["name"] == "Gran Vía de Colón")
    return place.line(avenue["points"]).buffer(avenue["width"] / 2 + 4)


def until(old: list[Building], new: list[Building], geography: dict) -> list[Building]:
    """End each old house when a house of today takes a good part of its ground, or when the Gran Vía went through it."""
    return madrid.until(old, new, [(GRAN_VIA + 4, gran_via(geography))])


def villages(entries: list[dict], centres: np.ndarray, closed: BaseGeometry) -> list[Building]:
    """The villages of the Vega until the city reached them (madrid/fabric.py)."""
    return madrid.villages(entries, centres, closed, seed=1238)


def farms(water: BaseGeometry, near: BaseGeometry, seed: int = 1491) -> list[Building]:
    """The farmsteads of Roman villas, the alquerías of the Islamic Vega, and the cortijos of the Vega and the hills
    from the 16th century on."""
    from atlas.derivations.city.quarters import farms as scattered

    ages = (((-50, 100, 300, 450), 35, (16, 30)), ((900, 1100, 1492, 1570), 45, (16, 30)), ((1500, 1700, 1900, 1990), 80, (14, 28)))
    return scattered(water, near, ages, seed=seed)
