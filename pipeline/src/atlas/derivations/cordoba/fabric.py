"""The houses of Córdoba before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Inside the walls the lots lie between today's streets, whose crooked lines are mostly those of the Islamic town.
Corduba's houses were of stone and brick around an atrium under red tiles; the Islamic town's of rammed earth and rubble,
limewashed, around a patio; the Castilian town kept those houses and built more of the same, two floors high by the
19th century. The suburbs of the emirate and the caliphate grew outwards from the medina and along the roads (`outward`
in madrid/fabric.py) and emptied after the sieges of 1010 to 1013, and the town of Madinat al-Zahra with them. Outside
the walls a house of today that came long after the city reached its place had one before it (`before`). Around the
city stand Roman villas, villages and the cortijos of the campiña.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.madrid import fabric as madrid
from atlas.derivations.madrid.modern import House
from atlas.importers.osm import Feature

# The Arab conquest, the end of the caliphate, the Castilian conquest, the boom of the 16th century and the 19th century:
# houses changed with each.
TURNS = (712, 1013, 1236, 1530, 1850)
TILES = 0.5
# Today's houses that came more than this many years after the city reached their place had one before them.
GAP = 35


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if start < 400:
        # Houses of stone and brick around an atrium, under red tiles, and a few blocks of flats.
        if throw < 0.12 and style != "roman":
            return roofed(Building(shape, "insula", rng.uniform(8, 11), start, end, seed=seed), 0.4)
        body = courtyard(shape, rng.uniform(4.5, 6)) if throw < 0.7 else madrid._smaller(shape, rng)
        return roofed(Building(body, "domus", rng.uniform(4.5, 7), start, end, seed=seed), 0.4)
    if start < 712:
        # The late Roman and Visigothic town: smaller houses of reused stone, rubble and earth.
        return roofed(Building(madrid._smaller(shape, rng) if throw < 0.6 else shape, "rammed", rng.uniform(3.4, 5.2), start, end, seed=seed), 0.45)
    if start < 1236:
        # Houses of rammed earth and rubble around a patio, limewashed or bare, under tiles.
        tall = rng.uniform(4.5, 8) if style == "zahra" else rng.uniform(3.6, 6.5)
        body = courtyard(shape, rng.uniform(3.5, 5)) if throw < 0.7 else madrid._smaller(shape, rng)
        kind = "whitewashed" if rng.random() < (0.55 if style in ("medina", "zahra") else 0.4) else "courtyard"
        return roofed(Building(body, kind, tall, start, end, seed=seed), 0.45)
    if start < 1530:
        tall = rng.uniform(4, 7)
        body = courtyard(shape, rng.uniform(4, 5.5)) if throw < 0.65 else madrid._smaller(shape, rng)
        return roofed(Building(body, "whitewashed" if rng.random() < 0.75 else "courtyard", tall, start, end, seed=seed), TILES)
    if start < 1850:
        tall = rng.uniform(5.5, 9.5)
        body = courtyard(shape, rng.uniform(4.5, 6.5)) if throw < 0.7 else shape
        return roofed(Building(body, "whitewashed" if rng.random() < 0.8 else "plastered", tall, start, end, seed=seed), TILES)
    tall = rng.uniform(7.5, 12)
    return roofed(Building(courtyard(shape, rng.uniform(5, 7)) if throw < 0.6 else shape, "whitewashed" if rng.random() < 0.7 else "plastered", tall, start, end, seed=seed), TILES)


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, walled: BaseGeometry, seed: int = 1236) -> list[Building]:
    """Every quarter of the geography. `closed` is ground without houses in every age; inside `walled` today's lanes stay open."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=300)
    closed = shapely.union_all([closed, madrid.lanes(features, walled, shapely.Polygon())])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    made = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=300, block=2400, lasts=(140, 320),
                    ranks=madrid.outward(geography, found))
    return [b for b in made if b.end - b.start >= 4]


def until(old: list[Building], new: list[Building]) -> list[Building]:
    """End each old house when a house of today takes a good part of its ground."""
    return madrid.until(old, new, [])


def before(found: list[House], growth: Growth, town: BaseGeometry, seed: int = 1900) -> list[Building]:
    """The houses that stood where a house of today stands, outside the walls, from the time the city reached the place:
    low whitewashed houses with a yard, and workshops."""
    rng = np.random.default_rng(seed)
    shapely.prepare(town)
    out = []
    for house_ in found:
        at = house_.shape.centroid
        reached = growth.year(at)
        if reached is None or town.contains(at):
            continue
        reached = max(reached, 1850)
        if house_.start - reached < GAP or house_.tags.get("building") in ("industrial", "warehouse", "garage", "hangar"):
            continue
        start, end = reached + int(rng.integers(0, 12)), house_.start - int(rng.integers(0, 3))
        if end - start < 15:
            continue
        seed_ = int(rng.integers(1, 32000))
        for part in place.polygons(house_.shape):
            outline = clean(part, 0.5)
            if outline is None or outline.area < 30:
                continue
            body = madrid._smaller(outline, rng) if outline.area > 120 else outline
            out.append(roofed(Building(body, "whitewashed" if rng.random() < 0.8 else "plastered", rng.uniform(4, 7.5), start, end, seed=seed_), TILES))
    return out


def villages(entries: list[dict], centres: np.ndarray, closed: BaseGeometry) -> list[Building]:
    """The villages around the city until it reached them (madrid/fabric.py)."""
    return madrid.villages(entries, centres, closed, seed=1241)


def farms(water: BaseGeometry, near: BaseGeometry, seed: int = 1241) -> list[Building]:
    """The farmsteads of Roman villas, the estates (munyas) of the emirs' court, and the cortijos of the campiña and the
    sierra's foot from the 15th century on."""
    from atlas.derivations.city.quarters import farms as scattered

    ages = (((-150, 50, 300, 450), 30, (16, 30)), ((800, 950, 1009, 1020), 30, (18, 34)), ((1350, 1700, 1850, 1980), 90, (14, 28)))
    return scattered(water, near, ages, seed=seed)
