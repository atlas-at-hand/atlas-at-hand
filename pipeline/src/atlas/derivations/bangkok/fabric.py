"""The houses of Bangkok before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Until the late 19th century most people lived by the water. A house was of teak or bamboo on posts, under a steep roof
of palm thatch or, for those who could pay, of clay tiles. Along the river and the bigger canals many lived on rafts
moored to the bank. Behind the banks lay orchards, and behind them rice fields. The Chinese of Sampheng built rows of
brick shops under tiles, and from the 1860s rows of shophouses of brick and plaster lined the new roads.

`banks` in the geography say where houses lined the water, and how many, in each year. `rafts` say the same for the
floating houses. `towns` are quarters laid out by rule between today's lanes, and `villages` strings of houses along
the nearest canal at places that keep their names. Farms stand in small groups along the canals in the country, until
the city reaches them.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.beijing.fabric import _village, lanes
from atlas.derivations.city import built, place, shores
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import box_around, courtyard, outlines as grown_by
from atlas.derivations.london.fabric import rows
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.xian.fabric import built as filled
from atlas.importers.osm import Feature

# The fall of Ayutthaya, after which Taksin rebuilt the town, and the move of the capital to the east bank.
TURNS = (1767, 1782)
LOT = 260
# A house of wood on posts lasted a few decades: after about this many years another one stands on the lot.
LASTS = (40, 90)
# Houses along a bank stand this far apart along it, and this far from the water, in metres.
GAP, BACK = (13.0, 22.0), (2.0, 7.0)
# Rafts lie this far apart along the bank, and this far out on the water.
RAFT_GAP, OUT = (8.0, 12.0), (5.0, 9.0)
# Farms along the canals: where groups of them stand, in metres apart along the water, and how many in a group.
FARM_GAP, FARM_GROUP = (180.0, 520.0), (1, 5)
WATERS = {"river", "canal", "stream"}
# Metres from the outline before at which a place inside the next outline of the growing city is reached last.
SPREAD = 3000
# Half the width of today's roads in the growing city, by kind. The main ones, and the canals, have rows of shophouses.
ROADS = {"trunk": 10.0, "primary": 9.0, "secondary": 7.5, "tertiary": 6.0, "unclassified": 4.0, "residential": 3.5}
MAIN = {"trunk", "primary", "secondary", "tertiary"}
# A shophouse row is three or four shops wide and 12 to 15 m deep. Wooden houses stand this far apart in the old
# city's next blocks, and further apart by one metre for every `THINS` metres out.
SHOPS, HOMES, THINS = (12.0, 14.0), 30.0, 120.0
# Where the city is less dense than this share of the old city's next blocks, no houses stand away from the lanes.
INFILL = 0.45


def _bank(water: BaseGeometry, zone: BaseGeometry, gap: tuple[float, float], offset: float, rng: np.random.Generator) -> list[tuple[float, float, float]]:
    """Places along the banks of the water inside the zone, `offset` metres from the water (negative: out on it), each
    with the bearing of the bank there."""
    edge = shapely.make_valid(water.buffer(offset, quad_segs=2)).boundary.intersection(zone)
    out = []
    for line in shapely.get_parts(shapely.line_merge(edge) if edge.geom_type == "MultiLineString" else edge):
        if line.geom_type != "LineString" or line.length < 20:
            continue
        at = rng.uniform(0, gap[0])
        while at < line.length - 2:
            p, q = line.interpolate(max(at - 2, 0)), line.interpolate(min(at + 2, line.length))
            here = line.interpolate(at)
            out.append((here.x, here.y, float(np.arctan2(q.y - p.y, q.x - p.x))))
            at += rng.uniform(*gap)
    return out


def _water(water: shores.Waters, year: int) -> BaseGeometry:
    """The water in a year: that of the age it falls in, or today's after the last change."""
    return next((shape for until, shape in water.ages if year <= until), water.today)


def _box(x: float, y: float, along: float, long: float, wide: float, toward: float = 0.0) -> shapely.Polygon:
    """A rectangle `long` along the bearing `along` and `wide` across it, moved `toward` metres across."""
    u = np.array([np.cos(along), np.sin(along)])
    v = np.array([-u[1], u[0]])
    middle = np.array([x, y]) + v * toward
    ring = [middle + u * a * long / 2 + v * b * wide / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return shapely.geometry.polygon.orient(shapely.Polygon(ring))


def _quarter(entry: dict, shape: BaseGeometry) -> Quarter:
    years = np.array([place.year(y) for y, _ in entry["levels"]])
    return Quarter(entry["name"], shape, years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", LOT))


def stilt(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, tiled: float = 0.2) -> Building:
    """A house of wood on posts under a steep roof, of thatch or of tiles."""
    seed = int(rng.integers(1, 32000))
    if rng.random() < tiled:
        return roofed(Building(shape, "shinden", rng.uniform(5.0, 6.5), start, end, seed=seed, paved=False), 0.95)
    return roofed(Building(shape, "kayabuki", rng.uniform(4.2, 5.5), start, end, seed=seed, paved=False), 0.9)


def banks(geography: dict, water: shores.Waters, closed: BaseGeometry, seed: int = 1782) -> list[Building]:
    """Rows of houses on posts along the river and the canals, their gables to the water."""
    rng = np.random.default_rng(seed)
    out = []
    # The towns have houses of their own down to the water.
    towns_ = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    for entry in geography["banks"]:
        zone = place.area(entry["area"]).difference(towns_)
        wet = _water(water, place.year(entry.get("water", "now")))
        quarter = _quarter(entry, zone)
        for x, y, along in _bank(wet, zone, tuple(entry.get("gap", GAP)), float(rng.uniform(*BACK)) + 5, rng):
            long, wide = rng.uniform(8, 13), rng.uniform(5, 7.5)
            # The house's middle lies on the line, so it reaches half its length towards the water.
            shape = _box(x, y, along + np.pi / 2, long, wide)
            if closed.intersects(shape):
                continue
            for start, end in quarter.spans(rng.random(), rng):
                while end - start >= 12:
                    until = end if end - start < LASTS[1] else start + int(rng.integers(*LASTS))
                    out.append(stilt(shape, start, min(until, end), rng, entry.get("tiled", 0.2)))
                    start = until
    return out


def rafts(geography: dict, water: shores.Waters, seed: int = 1851) -> list[Building]:
    """Houses on rafts of bamboo moored in rows along the banks, under roofs of palm thatch."""
    rng = np.random.default_rng(seed)
    out = []
    for entry in geography["rafts"]:
        zone = place.area(entry["area"])
        wet = _water(water, place.year(entry.get("water", "now")))
        quarter = _quarter(entry, zone)
        for x, y, along in _bank(wet, zone, RAFT_GAP, -float(rng.uniform(*OUT)), rng):
            shape = _box(x, y, along, rng.uniform(7, 11), rng.uniform(4.5, 6))
            for start, end in quarter.spans(rng.random(), rng):
                if end - start >= 8:
                    out.append(roofed(Building(shape, "kayabuki", rng.uniform(3.0, 3.8), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.85))
    return out


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1783, turns: tuple[int, ...] = TURNS) -> list[Building]:
    """The quarters of the walled towns, the palaces, and the Chinese and later quarters, laid out between today's lanes. The houses
    changed in the years `turns` when the city did, as Sukhothai's did in others."""
    styles = {entry["name"]: [(place.year(y), s) for y, s in entry["styles"]] for entry in geography["towns"]}
    found = filled(quarters(geography["towns"], lot=LOT))
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]), half=2.0)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style = [s for year, s in styles[quarter.name] if year <= start][-1:] or [styles[quarter.name][0][1]]
        return house(style[0], shape, start, end, rng)

    return laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=turns, rng=np.random.default_rng(seed), lot=LOT,
                    block=2200, lasts=LASTS)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "palace":
        # Halls and galleries of a palace or a noble's compound around their courts, of brick under glazed tiles.
        wing = min(11.0, max(6.0, shape.area**0.5 / 5))
        return roofed(Building(courtyard(shape, wing) if throw < 0.6 else _shrunk(shape, rng, 0.8, None), "wat", rng.uniform(6, 9), start, end, seed=seed), 0.9)
    if style == "nobles":
        # Wooden houses of the nobles' households, some under tiles, around a yard with fruit trees.
        return stilt(_shrunk(shape, rng, rng.uniform(0.5, 0.8), rng.uniform(7, 10)), start, end, rng, 0.6)
    if style == "chinese":
        # Rows of brick shops and houses of the Teochew under grey-red tiles, one or two floors.
        return roofed(Building(shape, "siheyuan", rng.uniform(4.5, 7.5), start, end, seed=seed), 0.5)
    if style == "shophouse" and start >= 1860:
        # Rows of shophouses of brick and plaster, two or three floors, under tiles.
        return roofed(Building(shape, "plastered", rng.uniform(7, 10), start, end, seed=seed), 0.42)
    if style == "wooden" and start >= 1880:
        # Wooden houses on the ground and on posts, under corrugated iron, from the 1880s to the 1960s.
        return roofed(Building(_shrunk(shape, rng, rng.uniform(0.6, 0.85), rng.uniform(6, 9)), "mokuzo", rng.uniform(5.5, 7.5), start, end, seed=seed), 0.5)
    # Houses of wood on posts, most under thatch, in a yard with fruit trees.
    return stilt(_shrunk(shape, rng, rng.uniform(0.5, 0.8), None), start, end, rng, 0.25 if start > 1800 else 0.12)


def _shrunk(shape: shapely.Polygon, rng: np.random.Generator, long: float, deep: float | None) -> shapely.Polygon:
    """A rectangle in the lot along its longer side, `long` of its length, `deep` metres deep, at the front."""
    corners = box_around(shape)
    a, b = corners[1] - corners[0], corners[3] - corners[0]
    along, across = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a)
    length, width = np.hypot(*along), np.hypot(*across)
    depth = min(deep or rng.uniform(5.5, 8.0), width * 0.75)
    u, v = along / length, across / width
    start = corners[0] + along * (1 - long) * rng.uniform(0.2, 0.8) + across * 1.0
    ring = [start, start + u * length * long, start + u * length * long + v * depth, start + v * depth]
    form = shapely.geometry.polygon.orient(shapely.Polygon(ring)).intersection(shape)
    return form if form.geom_type == "Polygon" and form.area > 12 else shape


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1700, turns: tuple[int, ...] = TURNS) -> list[Building]:
    """Villages at the places that keep their names, strung along the nearest canal, each of its own size and shape."""
    rng = np.random.default_rng(seed)
    lines = [f for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") in WATERS and f.tags.get("name")]
    ways = [place.plane(f.shape) for f in lines]
    tree = shapely.STRtree(ways)
    entries = []
    for entry in geography["villages"]:
        at = shapely.Point(place.spot(entry["at"]))
        reach = entry["radius"] * float(np.exp(rng.normal(0, 0.3)))
        ring = _village(at, reach, ways[int(tree.nearest(at))], True, rng)
        entries.append(_quarter({**entry, "lot": 340}, ring))

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return stilt(_shrunk(shape, rng, rng.uniform(0.45, 0.7), None), start, end, rng, 0.1 if start < 1800 else 0.25)

    return laid_out(entries, closed, [], build, turns=turns, rng=rng, lot=340, block=1800, lasts=LASTS)


def farms(features: list[Feature], water: BaseGeometry, near: BaseGeometry, data_dir: Path, seed: int = 1855) -> list[Building]:
    """Farmhouses in small groups along the canals among the fields, from when the canal was there until the city came.

    A group stands from a year drawn between 1350 and 1900, more of them later, and is gone when satellites first see
    its hectare built over, or by 1990 where the ground is still open.
    """
    rng = np.random.default_rng(seed)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") in WATERS and f.tags.get("name")]
    shapely.prepare(near)
    groups = []
    for line in lines:
        at = rng.uniform(0, FARM_GAP[1])
        while at < line.length:
            p, q = line.interpolate(max(at - 3, 0)), line.interpolate(min(at + 3, line.length))
            here = line.interpolate(at)
            if not near.contains(here) and max(abs(here.x), abs(here.y)) < place.HALF * 0.97:
                groups.append((here.x, here.y, float(np.arctan2(q.y - p.y, q.x - p.x))))
            at += rng.uniform(*FARM_GAP)
    if not groups:
        return []
    x, y, _ = np.array(groups).T
    ends = built.years(built.shares(data_dir, x, y), rng.random(len(x)))
    out = []
    wet = shapely.prepared.prep(water.buffer(3))
    for (gx, gy, along), gone in zip(groups, ends.tolist(), strict=True):
        start = int(1350 + 550 * rng.power(2.2))
        end = min(int(gone), 1990 + int(rng.integers(0, 30)))
        if end - start < 20:
            continue
        side = rng.choice((-1, 1))
        for i in range(int(rng.integers(*FARM_GROUP)) + 1):
            ax = gx + np.cos(along) * i * rng.uniform(16, 26)
            ay = gy + np.sin(along) * i * rng.uniform(16, 26)
            shape = _box(ax, ay, along + np.pi / 2, rng.uniform(8, 12), rng.uniform(5, 7), side * rng.uniform(16, 24))
            if wet.intersects(shape):
                continue
            out.append(stilt(shape, start + int(rng.integers(0, 20)), end, rng, 0.08 if start < 1850 else 0.3))
    return out


class Spread:
    """When the city reached a place inside its outline of a year: the farther from the outline before, the later, give
    or take a tenth of the time between them, so that the city spreads outwards instead of filling the fields evenly.
    The first outline spreads from the old city, from 30 years before it."""

    def __init__(self, old: shapely.Polygon, entries: list[dict]):
        steps = grown_by(entries)
        self.steps = [(year, prep(shape), before) for (year, shape), before in zip(steps, [old, *(shape for _, shape in steps[:-1])], strict=True)]
        self.first = steps[0][0] - 30

    def year(self, at: shapely.Point, rng: np.random.Generator) -> int | None:
        last = self.first
        for year, shape, before in self.steps:
            if shape.contains(at):
                share = np.clip(before.distance(at) / SPREAD + rng.normal(0, 0.1), 0, 1)
                return int(last + (year - last) * share)
            last = year
        return None


def suburbs(geography: dict, features: list[Feature], closed: BaseGeometry, canals: BaseGeometry, seed: int = 1906) -> list[Building]:
    """The city that grew from 1906 to 1958 outside the old one: rows of shophouses along the main roads and the canals,
    wooden houses on posts in gardens along the lanes, and near the old city more of them between the lanes. Each comes
    some years after the city reached its place, and today's houses replace them."""
    rng = np.random.default_rng(seed)
    old = place.area(geography["old"])
    spread = Spread(old, geography["later"])
    grown = shapely.union_all([shape for _, shape in grown_by(geography["later"])])
    towns = shapely.union_all([old, *(place.area(t["area"]) for t in geography["towns"])])
    roads, main = [], []
    for f in features:
        half = ROADS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        line = place.plane(f.shape)
        if line.length > 6 and line.intersects(grown):
            roads.append(line.buffer(half, quad_segs=2))
            if f.tags["highway"] in MAIN:
                main.append(line)
    fronts = prep(shapely.union_all([*main, canals]).buffer(16))
    blocks = place.polygons(grown.difference(shapely.union_all([towns, closed, *roads])))
    out = []
    for block in blocks:
        if block.area < 400:
            continue
        middle = block.representative_point()
        away = old.distance(middle)
        dense = float(np.exp(-away / 3500))
        for shape in rows(block, rng.uniform(*SHOPS), 13.0, rng):
            at = shape.centroid
            front = fronts.contains(at)
            if rng.random() < (0.25 + 0.7 * dense if front else 0.2 + 0.5 * dense):
                start = (spread.year(at, rng) or 1958) + int(rng.exponential(6))
                if front:
                    out.append(house("shophouse", shape, max(start, 1900), max(start + 10, int(rng.integers(1965, 2010))), rng))
                else:
                    # Along the lanes, a wooden house in its garden.
                    out.append(stilt(_shrunk(shape, rng, rng.uniform(0.55, 0.8), rng.uniform(7, 9)), start, max(start + 10, int(rng.integers(1960, 2000))), rng, 0.6))
        # Farther out the houses keep to the roads and lanes, with fields and orchards behind them.
        inner = block.buffer(-14, join_style="mitre")
        if inner.is_empty or dense < INFILL:
            continue
        step = HOMES + away / THINS
        x0, y0, x1, y1 = inner.bounds
        turn = rng.uniform(0, np.pi)
        inside = prep(inner)
        for x in np.arange(x0 + rng.uniform(0, step), x1, step):
            for y in np.arange(y0 + rng.uniform(0, step), y1, step):
                x_, y_ = x + rng.normal(0, step * 0.2), y + rng.normal(0, step * 0.2)
                if rng.random() > 0.35 + 0.5 * dense or not inside.contains(shapely.Point(x_, y_)):
                    continue
                at = shapely.Point(x_, y_)
                start = (spread.year(at, rng) or 1958) + int(rng.exponential(8))
                shape = _box(x_, y_, turn + rng.normal(0, 0.1), rng.uniform(8, 12), rng.uniform(6, 8))
                out.append(stilt(shape, start, max(start + 10, int(rng.integers(1960, 2000))), rng, 0.6))
    return out
