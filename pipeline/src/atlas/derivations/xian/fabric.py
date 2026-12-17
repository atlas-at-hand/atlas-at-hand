"""The houses of Xi'an before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Banpo is a ring of round huts. Han Chang'an and the palaces are courts of rammed earth and timber. The Sui and Tang
city is its plan of walled wards (grid.py), each with its cross of lanes and its houses around courts, fuller near the
palaces than in the far south, where the wards held fields. After 904 the town shrank to the old Imperial City, and
the Ming walled a larger one, whose lanes are mostly today's.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.ops import substring

from atlas.derivations.beijing.fabric import lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.xian import grid
from atlas.importers.osm import Feature

# The end of the Tang city, the Ming walls, and the 1950s: houses changed with each.
TURNS = (904, 1370, 1955)
# A house of rammed earth and timber lasted long: after about this many years another one stands on the lot.
LASTS = (260, 560)
# Square metres of a lot in each kind of ward.
WARD_LOTS = {"north": 900, "middle": 620, "south": 700, "far": 1000, "market": 170}
# Farms among the fields: from and until when, how many, and the length of their sides.
FARMS = (((-300, -100, 500, 900), 240, (10, 16)), ((950, 1300, 1930, 1990), 340, (12, 20)))
# Before about this year houses were of rammed earth and timber, after it of grey brick.
BRICK = 1370
# Huts of Banpo stand at least this far apart, and leave a square in the middle of the village.
HUT_GAP, PLAZA = 12.5, 32.0
# How much a lot's nearness to its ward's lanes counts in when it is built on, against chance.
NEAR_LANE = 0.5


class Built(Quarter):
    """A quarter whose houses come and go in the years its shares say. The shared quarters spread each house's first
    and last year over a few years, which leaves a palace or a town nearly empty in the year it was built."""

    def spans(self, rank: float, rng: np.random.Generator) -> list[tuple[int, int]]:
        every = np.arange(self.years[0], self.years[-1] + 1)
        on = np.interp(every, self.years, self.shares) > rank
        edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
        return [(int(every[a]), int(every[min(b, len(every) - 1)])) for a, b in zip(edges[::2], edges[1::2], strict=True)]


def built(found: list[Quarter]) -> list[Quarter]:
    return [Built(q.name, q.area, q.years, q.shares, q.lot) for q in found]


def kind_of(ward: grid.Ward) -> str:
    """Which `levels` of the geography a ward follows, by where it lies."""
    if ward.kind == "market":
        return "market"
    if ward.row > 0 or (ward.row >= -2 and abs(ward.column) <= 2):
        return "north"
    if ward.row <= -8 or (ward.row <= -6 and abs(ward.column) >= 3):
        return "far"
    if ward.row <= -6 or (ward.row <= -4 and abs(ward.column) == 4):
        return "south"
    return "middle"


def banpo(entry: dict, seed: int = 4800) -> list[Building]:
    """Round huts half sunk into the ground, around a square with a large house, inside the village's ditch."""
    rng = np.random.default_rng(seed)
    ring = place.area(entry["area"]).buffer(-9)
    middle = ring.centroid
    years = np.array([place.year(y) for y, _ in entry["levels"]])
    village = Built(entry["name"], ring, years, np.array([s for _, s in entry["levels"]], float), entry["lot"])
    out, spots = [], []
    x0, y0, x1, y1 = ring.bounds
    for x, y in rng.uniform((x0, y0), (x1, y1), (4000, 2)):
        at = shapely.Point(x, y)
        if not ring.contains(at) or at.distance(middle) < PLAZA or any(np.hypot(x - a, y - b) < HUT_GAP for a, b in spots):
            continue
        spots.append((x, y))
        rank = rng.random()
        for start, end in village.spans(rank, rng):
            if start < place.year("4500 BCE") or rng.random() < 0.6:
                shape = at.buffer(rng.uniform(2.1, 3.0), quad_segs=3)
            else:
                # Later huts were often square, with rounded corners.
                shape = place.rectangle(x, y, rng.uniform(4, 5.5), rng.uniform(4, 5.5), rng.uniform(0, 90)).buffer(0.6, quad_segs=1)
            out.append(roofed(Building(shapely.geometry.polygon.orient(shape), "hut", 0.9, start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.25))
    # The large house on the square, about 12 by 13 metres.
    big = place.rectangle(middle.x, middle.y + PLAZA * 0.55, 12.5, 13.5, 4)
    out.append(roofed(Building(shapely.geometry.polygon.orient(big), "hut", 1.4, int(years[1]), int(years[-2]), seed=4500, paved=False), 0.8))
    return out


def ancient(geography: dict, closed: BaseGeometry, seed: int = 582) -> list[Building]:
    """The town of Banpo, Han Chang'an with its palaces, the palaces of the Tang outside the wards, and the town of 904."""
    entries = [e for e in geography["ancient"] if e.get("style") != "banpo"]
    styles = {e["name"]: e["style"] for e in entries}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    made = laid_out(built(quarters(entries)), closed, geography["gardens"], build, turns=TURNS[:2], rng=np.random.default_rng(seed), lot=520, block=4000, lasts=LASTS)
    return [*made, *(house for e in geography["ancient"] if e.get("style") == "banpo" for house in banpo(e))]


def tang(plan: grid.Plan, geography: dict, closed: BaseGeometry, seed: int = 618) -> list[Building]:
    """The houses of the wards and the markets, from 582 to 904, and the offices of the Imperial City.

    Where a palace of the Tang took a ward, as the Xingqing Palace did in 714, the ward's houses end in that year.
    """
    levels = {name: (np.array([place.year(y) for y, _ in rows]), np.array([s for _, s in rows], float)) for name, rows in geography["tang"]["levels"].items()}
    later = [(place.area(e["area"]), place.year(e["levels"][0][0])) for e in geography["ancient"] if e.get("style") == "palace" and place.year(e["levels"][0][0]) > 582]
    found = []
    for ward in plan.wards:
        kind = kind_of(ward)
        years, shares = levels[kind]
        area = ward.shape.buffer(-grid.WARD_WALL[0] - 1.5, join_style="mitre").difference(ward.lanes)
        for palace, start in later:
            if area.intersects(palace):
                cut = years < start
                found.append(Quarter(ward.name, area.intersection(palace), np.append(years[cut], start), np.append(shares[cut], 0.0), WARD_LOTS[kind]))
                area = area.difference(palace)
        found.append(Quarter(ward.name, area, years, shares, WARD_LOTS[kind]))
    markets = {w.name for w in plan.wards if w.kind == "market"}
    # The offices of the Imperial City, and the Palace City's halls and courts around its axis.
    offices = np.array([[582, 0], [583, 0.4], [586, 0.5], [650, 0.72], [880, 0.7], [881, 0.45], [904, 0]], float)
    found.append(Quarter("Imperial City", plan.imperial.buffer(-12), offices[:, 0].astype(int), offices[:, 1], 1500))
    halls = np.array([[582, 0], [583, 0.6], [586, 0.68], [663, 0.62], [700, 0.55], [880, 0.5], [881, 0.3], [904, 0]], float)
    x0, y0, x1, y1 = plan.palace.bounds
    axis = shapely.box((x0 + x1) / 2 - 60, y0, (x0 + x1) / 2 + 60, y1)
    found.append(Quarter("Palace City", plan.palace.buffer(-14).difference(axis), halls[:, 0].astype(int), halls[:, 1], 2600))

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if quarter.name in ("Imperial City", "Palace City"):
            return house("palace", shape, start, end, rng)
        if quarter.name in markets:
            return house("shop", shape, start, end, rng)
        return house("tang", shape, start, end, rng)

    return laid_out(built(found), closed, geography["gardens"], build, turns=TURNS[:1], rng=np.random.default_rng(seed), lot=620, block=5000, lasts=LASTS, rank=along(plan))


def along(plan: grid.Plan, pull: float = NEAR_LANE):
    """A rank for the lots of a ward that is lower near its lanes, so that a ward that is not full has its houses along
    them and its fields in the corners."""
    reach = {}
    for ward in plan.wards:
        x0, y0, x1, y1 = ward.shape.bounds
        reach[ward.name] = (ward.lane_lines(), min(x1 - x0, y1 - y0) / 4)

    def rank(quarter: Quarter, shape: shapely.Polygon, first: float) -> float:
        if quarter.name not in reach:
            return first
        lines, far = reach[quarter.name]
        return (1 - pull) * first + pull * min(1.0, shape.centroid.distance(lines) / far)

    return rank


def ward_walls(plan: grid.Plan) -> list[Building]:
    """The earthen walls around the wards and the markets, as low pieces between their gates, 583 to about 904."""
    width, height = grid.WARD_WALL
    rng = np.random.default_rng(583)
    out = []
    for ward in plan.wards:
        gates = ward.lanes.buffer(1)
        ring = ward.shape.exterior.difference(gates)
        for line in shapely.get_parts(ring):
            # Pieces of about 60 metres follow the slope of the ground.
            count = max(1, round(line.length / 60))
            for i in range(count):
                piece = substring(line, line.length * i / count, line.length * (i + 1) / count)
                strip = piece.buffer(width / 2, cap_style="flat", join_style="mitre")
                if strip.area < 10:
                    continue
                start, end = 583 + int(rng.integers(0, 6)), 904 + int(rng.integers(5, 60))
                tall = height + (1.0 if ward.kind == "market" else 0.0)
                out.append(Building(shapely.geometry.polygon.orient(strip), "rammed", tall, start, end, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, open_now: BaseGeometry, seed: int = 1370) -> list[Building]:
    """The quarters since the Ming. `closed` is ground without houses in every age, and `open_now` is today's parks and wide streets."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    stays = {entry["name"] for entry in geography["towns"] if entry.get("stays")}
    found = built(quarters(geography["towns"], lot=420))
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]))
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        # Today's outlines miss some small houses of the lanes of the old city. Where none is mapped, an older one stays.
        if quarter.name in stays and end >= quarter.years[-1] and not open_now.intersects(shape):
            end = place.NOW
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=TURNS[2:], rng=np.random.default_rng(seed), lot=420, block=3000, lasts=LASTS)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "palace":
        # Halls of palaces and offices around their courts, on low platforms. The halls of a palace were large, so its
        # lots are, and a court's sides are rows of halls and galleries.
        kind = "rammed" if start < BRICK else "palatial" if throw >= 0.75 else "siheyuan"
        wing = min(16.0, max(9.0, shape.area**0.5 / 4.5))
        return roofed(Building(courtyard(shape, wing) if throw < 0.75 else shape, kind, rng.uniform(8, 13), start, end, seed=seed), 0.5)
    if style == "shop":
        # Rows of shops and stores in the markets.
        return roofed(Building(shape, "rammed", rng.uniform(3.6, 5.5), start, end, seed=seed), 0.45)
    if style == "market":
        return roofed(Building(shape, "rammed", rng.uniform(3.4, 4.8), start, end, seed=seed), 0.42)
    if style == "han":
        # Houses of rammed earth around a yard, under tiles.
        return roofed(Building(courtyard(shape, 4.5) if throw < 0.6 else shape, "rammed", rng.uniform(3.4, 5.0), start, end, seed=seed), 0.42)
    if style in ("tang", "town") and start < BRICK:
        # Courtyard houses of whitewashed earth and red timber under grey tiles. The rich had several courts.
        wing = 6 if shape.area > 800 else 5
        return roofed(Building(courtyard(shape, wing) if throw < 0.7 else shape, "rammed", rng.uniform(3.8, 5.4) if throw < 0.92 else rng.uniform(6.5, 9), start, end, seed=seed), 0.45)
    if style == "banner":
        # The bannermen's houses were small, each around its yard.
        return roofed(Building(courtyard(shape, 4) if throw < 0.6 else shape, "siheyuan", rng.uniform(3.4, 4.4), start, end, seed=seed), 0.45)
    # Houses of the lanes: rooms of grey brick on both sides of a long, narrow court.
    return roofed(Building(courtyard(shape, 4.5) if throw < 0.7 else shape, "siheyuan", rng.uniform(3.6, 5.0) if throw < 0.9 else rng.uniform(6.5, 8), start, end, seed=seed), 0.45)


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farms around the city, of rammed earth, and of grey brick in the last centuries."""
    out = []
    for farm in farms(water, near, FARMS, seed=1556):
        farm.kind = "rammed" if farm.start < 1600 else "siheyuan"
        out.append(farm)
    return out
