"""The houses of Lima before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Before the Spanish, farmers of the valley lived in villages among their fields: compounds of rooms of adobe and cane
under flat roofs of mats, behind low walls, near the huacas. The Spanish city of 1535 is a grid of blocks, split into
lots around patios: houses of adobe and quincha, cane plastered with mud, under flat roofs, since it hardly ever rains.
The earthquakes of 1687 and 1746 threw down most of them, and they were built again on the same lots, so lots lie
between today's streets in every age. Haciendas stand among the fields of the valley until the city reaches them.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import box_around, courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.cusco.fabric import lanes
from atlas.derivations.mexico_city.fabric import town
from atlas.importers.osm import Feature

# The Spanish city, the earthquakes of 1687 and 1746, and the end of the old houses: houses changed with each.
FOUNDED = 1535
TURNS = (FOUNDED, 1687, 1746, 1880)
LOT = 420


def compound(lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """A family's compound before the Spanish: two to five rooms of adobe along the sides of a yard, some behind a low
    wall. Some lots are only fields. They stand among the fields, so the ground around them is not drawn bare."""
    if rng.random() < 0.25:
        return []
    box = box_around(lot)
    middle = box.mean(axis=0)
    out: list[Building] = []
    seed = int(rng.integers(1, 32000))
    first = start - 40 if start <= place.here().first + 20 else start + int(rng.integers(0, 15))
    sides = [(box[i], box[(i + 1) % 4]) for i in range(4)]
    for a, b in sides:
        length = float(np.hypot(*(b - a)))
        if length < 9 or rng.random() < 0.45:
            continue
        along = (b - a) / length
        inward = middle - (a + b) / 2
        inward -= along * (inward @ along)
        inward /= max(float(np.hypot(*inward)), 1e-9)
        cut = rng.uniform(0.25, 0.75) * length
        p = a + along * rng.uniform(1.5, 3) + inward * 1.2
        q = p + along * min(cut, rng.uniform(5, 9))
        deep = rng.uniform(3.5, 5)
        room = clean(shapely.Polygon([p, q, q + inward * deep, p + inward * deep]), 0.3)
        if room is not None and lot.buffer(1).contains(room) and room.area > 12:
            out.append(Building(room, "adobe", rng.uniform(2.2, 2.9), first, end, seed=seed + len(out), paved=False))
    inner = lot.buffer(-0.6)
    if out and rng.random() < 0.5 and inner.geom_type == "Polygon" and (wall := clean(courtyard(inner, 0.6), 0.3)) is not None and len(wall.interiors) == 1:
        out.append(Building(wall, "adobe", 1.5, first, end, seed=seed, paved=False))
    return out


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """A house of the Spanish city: rooms around one or two patios, or a single room on a narrow lot."""
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if start < FOUNDED:
        return compound(shape, start, end, rng)
    if style == "core":
        # One or two floors around a patio, the upper one of quincha with closed wooden balconies on the street.
        tall = rng.uniform(4.5, 6.5) if start < 1600 else rng.uniform(6, 9)
        kind = "bayed" if start > 1600 and throw < 0.7 else "mudbrick"
        return [Building(courtyard(shape, rng.uniform(6, 8)) if throw < 0.8 else shape, kind, tall, start, end, seed=seed)]
    if style == "port":
        return [Building(courtyard(shape, 5) if throw < 0.5 else _smaller(shape, rng), "bayed" if throw < 0.3 else "mudbrick", rng.uniform(4, 7), start, end, seed=seed)]
    # The quarters around the middle: houses of one floor and rows of rooms along narrow alleys (callejones).
    if throw < 0.3:
        return [Building(_smaller(shape, rng), "mudbrick", rng.uniform(3.2, 4.2), start, end, seed=seed, paved=start > 1700)]
    return [Building(courtyard(shape, 5) if throw < 0.7 else shape, "mudbrick", rng.uniform(3.4, 5), start, end, seed=seed)]


def _smaller(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """A house that leaves a yard on its lot."""
    part = rng.uniform(0.55, 0.8)
    return clean(shapely.affinity.scale(shape, part, part), 0.4) or shape


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, gardens: list[dict], seed: int = 1535) -> list[Building]:
    """The quarters of the Spanish city on lots between today's streets. `closed` is ground without houses in every age, and
    nothing stands in a garden while it is one."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]))])
    made: list[Building] = []

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        made.extend(house(styles[quarter.name], shape, start, end, rng))
        return Building(shape, "hall", 0, start, start)

    laid_out(found, closed, gardens, build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=4200)
    return [b for b in made if b.end - b.start >= 4]


def villages(geography: dict, closed: BaseGeometry, seed: int = 1100) -> list[Building]:
    """The villages of the valley: farmers around the huacas before the Spanish, the towns of the Indians and the old towns by the sea after them."""
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        ring = town(place.spot(entry["at"]), entry["size"], entry.get("turn", 0), rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", 500)))
    made: list[Building] = []

    def build(_, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        made.extend(house("village", shape, start, end, rng))
        return Building(shape, "hall", 0, start, start)

    laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=LOT, block=1500)
    return [b for b in made if b.end - b.start >= 4]


def countryside(valley: BaseGeometry, near: BaseGeometry, ages: list[dict], seed: int = 1600) -> list[Building]:
    """Farms scattered over the watered valley, away from the towns: compounds of adobe before the Spanish, and the houses
    of the haciendas and smallholdings after them, each with its yards. `ages` gives for each the years in which its farms
    began and ended and how many there were in the whole valley."""
    rng = np.random.default_rng(seed)
    out: list[Building] = []
    inside, town = prep(valley.buffer(-40)), prep(near.buffer(120))
    for age in ages:
        first, last = (place.year(y) for y in age["start"]), (place.year(y) for y in age["end"])
        (a, b), (c, d) = first, last
        for x, y in rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, (age["count"] * 3, 2)):
            at = shapely.Point(x, y)
            if not inside.contains(at) or town.contains(at):
                continue
            start, end = int(rng.integers(a, b)), int(rng.integers(c, d))
            if age["kind"] == "compound":
                lot = place.rectangle(x, y, rng.uniform(18, 30), rng.uniform(16, 26), rng.uniform(0, 90))
                out += compound(shapely.geometry.polygon.orient(lot), start, end, rng)
            else:
                side = rng.uniform(*age["size"])
                lot = shapely.geometry.polygon.orient(place.rectangle(x, y, side, side * rng.uniform(0.7, 1.2), rng.uniform(0, 90)))
                out.append(Building(courtyard(lot, rng.uniform(5, 8)), "mudbrick", rng.uniform(3.5, 6), start, end, seed=int(rng.integers(1, 32000)), paved=False))
    return [b for b in out if b.end - b.start >= 4]
