"""The houses of Seville before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Valencina's people lived in round huts among ditches. Spal and Hispalis had houses of earth, then of stone and brick around
an atrium. Inside the wall of about 1100 the lots lie between today's streets, whose crooked lines are mostly those of the
Islamic town, with houses of rammed earth and brick around a patio. The Castilian town kept them and built more of the
same, two floors high by the 18th century and with ever more flat roofs. Triana and the suburbs grew outwards from the
river and the gates (`outward` in madrid/fabric.py). Outside the walls a house of today that came long after the city
reached its place had one before it (`before`). Around the city stand Roman villas, the farms (alquerías) of the Aljarafe
and the haciendas of the olive growers.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Waters
from atlas.derivations.madrid import fabric as madrid
from atlas.derivations.madrid.modern import House
from atlas.importers.osm import Feature

# The Arab conquest, the taifa's kings, the Castilian conquest, the trade with the Indies and the 19th century: houses
# changed with each.
TURNS = (-206, 712, 1023, 1248, 1503, 1850)
TILES = 0.5
# Today's houses that came more than this many years after the city reached their place had one before them.
GAP = 35
# A house that the river left fewer years than this is left out.
SHORTEST = 15


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if style == "hut":
        at, wide = shape.representative_point(), rng.uniform(2.2, 3.4)
        return roofed(Building(at.buffer(wide, quad_segs=2), "hut", rng.uniform(1.6, 2.2), start, end, seed=seed, paved=False), 0.8)
    if start < -206:
        # Houses of mud brick on stone feet, as in the Phoenician towns of the coast.
        return Building(madrid._smaller(shape, rng), "adobe", rng.uniform(2.8, 4.2), start, end, seed=seed)
    if start < 450:
        # Houses of stone and brick around an atrium, under red tiles, and in Hispalis a few blocks of flats.
        if throw < 0.1 and style != "roman":
            return roofed(Building(shape, "insula", rng.uniform(8, 11), start, end, seed=seed), 0.4)
        body = courtyard(shape, rng.uniform(4.5, 6)) if throw < 0.75 else madrid._smaller(shape, rng)
        return roofed(Building(body, "domus", rng.uniform(4.5, 7), start, end, seed=seed), 0.4)
    if start < 712:
        return roofed(Building(madrid._smaller(shape, rng) if throw < 0.6 else shape, "rammed", rng.uniform(3.4, 5.2), start, end, seed=seed), 0.45)
    if start < 1248:
        body = courtyard(shape, rng.uniform(3.5, 5)) if throw < 0.7 else madrid._smaller(shape, rng)
        kind = "whitewashed" if rng.random() < (0.55 if style == "medina" else 0.4) else "courtyard"
        return _topped(Building(body, kind, rng.uniform(3.6, 6.5), start, end, seed=seed), 0.55, rng)
    if start < 1503:
        body = courtyard(shape, rng.uniform(4, 5.5)) if throw < 0.65 else madrid._smaller(shape, rng)
        return _topped(Building(body, "whitewashed" if rng.random() < 0.7 else "courtyard", rng.uniform(4, 7), start, end, seed=seed), 0.75, rng)
    small = style in ("triana", "arrabal")
    if start < 1850:
        body = courtyard(shape, rng.uniform(4.5, 6.5)) if throw < (0.45 if small else 0.7) else shape
        return _topped(Building(body, "whitewashed" if rng.random() < 0.75 else "plastered", rng.uniform(4, 8) if small else rng.uniform(5.5, 10), start, end, seed=seed), 0.65, rng)
    tall = rng.uniform(5, 9.5) if small else rng.uniform(7.5, 12.5)
    return _topped(Building(courtyard(shape, rng.uniform(5, 7)) if throw < 0.6 else shape, "whitewashed" if rng.random() < 0.6 else "plastered", tall, start, end, seed=seed), 0.4, rng)


def _topped(building: Building, tiled: float, rng: np.random.Generator) -> Building:
    """With a roof of tiles on this share of the houses, and a flat one on the rest."""
    return roofed(building, TILES) if rng.random() < tiled else building


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, walled: BaseGeometry, seed: int = 1248) -> list[Building]:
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
            out.append(_topped(Building(body, "whitewashed" if rng.random() < 0.8 else "plastered", rng.uniform(4, 7.5), start, end, seed=seed_), 0.6, rng))
    return out


def villages(entries: list[dict], centres: np.ndarray, closed: BaseGeometry) -> list[Building]:
    """The villages around the city until it reached them (madrid/fabric.py)."""
    return madrid.villages(entries, centres, closed, seed=1253)


def farms(water: BaseGeometry, near: BaseGeometry, seed: int = 1253) -> list[Building]:
    """The Roman villas that pressed oil, the farms of the Aljarafe's villages under Ishbiliya, and the haciendas and
    cortijos from the 15th century on."""
    from atlas.derivations.city.quarters import farms as scattered

    ages = (((-50, 80, 300, 450), 45, (16, 32)), ((900, 1100, 1247, 1260), 55, (12, 24)), ((1400, 1700, 1850, 1980), 80, (16, 32)))
    return scattered(water, near, ages, seed=seed)


def dry(houses: list[Building], water: Waters) -> list[Building]:
    """Each house in the longest part of its years in which the river did not run over its ground. One that stands today
    keeps the years since the river left."""
    shapes = np.array([b.shape for b in houses], dtype=object)
    wet: dict[int, list[tuple[int, int]]] = {}
    first = place.here().first
    for until_, shape in water.ages:
        shapely.prepare(shape)
        for i in np.flatnonzero(shapely.intersects(shape, shapes)).tolist():
            wet.setdefault(i, []).append((first, until_ + 1))
        first = until_ + 1
    out = []
    for i, building in enumerate(houses):
        if i not in wet:
            out.append(building)
            continue
        free, at = [], building.start
        for a, b in wet[i]:
            if a > at:
                free.append((at, min(a, building.end)))
            at = max(at, b)
        free.append((at, building.end))
        start, end = free[-1] if building.end == place.NOW else max(free, key=lambda f: f[1] - f[0])
        if end - start >= SHORTEST:
            out.append(replace(building, start=start, end=end))
    return out
