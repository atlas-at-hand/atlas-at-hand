"""The houses of Shanghai before today's, of which nobody knows each, so they are estimates (city/quarters.py).

A house of the old town is Hangzhou's: timber and brick around a small court under dark tiles (hangzhou/fabric.py). In
the foreign settlements and Zhabei most people lived in lilong, terraces of narrow brick houses along lanes inside a
block, with shops around its edge. Builders put up a whole block at once, so here a block's rows share their years. The
blocks are those between today's streets, which there mostly keep the old ones. Offices, godowns, villas, mills and the
huts of the poor have lots of their own.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing import fabric as beijing
from atlas.derivations.beijing.fabric import lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import box_around, halves
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.hangzhou import fabric as hangzhou
from atlas.derivations.madrid.fabric import Field
from atlas.importers.osm import Feature

# The Taiping war and the 1950s: houses of the old town changed with each.
TURNS = (1862, 1955)
LASTS = (150, 320)
# Lots of the styles, in square metres.
LOTS = {"town": 280, "hong": 900, "works": 2600, "shanty": 85, "garden": 620}
# A terrace is as deep as this, the lane before it as wide as this, and it runs on for so many metres.
DEEP, LANE, LONG = (9.5, 12.0), (3.0, 4.2), (26.0, 46.0)
# The shops along the street are as deep as this, with a lane behind them.
SHOP, BEHIND = 9.0, 3.2
# A block larger than this is cut into estates of about ESTATE square metres.
BLOCK, ESTATE, SMALLEST = 13_000.0, 8_000.0, 700.0
# How many years a terrace stood before another took its place, and from when on some had a third floor.
TERRACE_LASTS, TALLER = (45, 110), 1916
# The streets that bound the blocks. Service ways and footpaths of today are left out.
STREETS = {"residential", "living_street", "unclassified", "tertiary", "secondary", "primary", "trunk"}
STREET = 5.0
# Of the houses that burned, the share that leaves walls, and for how many years.
LEFT, RUINED = 0.45, (3, 9)
FARMS = (((950, 1500, 1900, 1990), 620, (9, 15)), ((1400, 1850, 1950, 1995), 420, (9, 15)))


def ranks(entries: list[dict]):
    """The order in which a quarter's lots fill: from its line `grows` outwards, in patches, or by chance where it has none."""
    lines = {e["name"]: place.line(e["grows"]) for e in entries if "grows" in e}
    field = Field(np.random.default_rng(1843), size=130)

    def order(quarter: Quarter, pieces: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        chance = rng.random(len(pieces))
        if quarter.name not in lines or not pieces:
            return chance
        at = np.array([p.representative_point().coords[0] for p in pieces])
        near = shapely.distance(shapely.points(at), lines[quarter.name])
        return even(0.62 * near / max(float(near.max()), 1.0) + 0.28 * chance + 0.18 * field(at))

    return order


def even(values: np.ndarray) -> np.ndarray:
    """The values' places in their order, spread evenly between 0 and 1."""
    out = np.empty(len(values))
    out[np.argsort(values, kind="stable")] = (np.arange(len(values)) + 0.5) / len(values)
    return out


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, part: int = 0, parts: int = 1, seed: int = 1292) -> list[Building]:
    """The quarters of the town, the settlements and Zhabei, or every one in `parts` of them. Each has its own chance, so
    that several processes make the same city as one."""
    entries = geography["towns"]
    order = ranks(entries)
    out: list[Building] = []
    for at, (entry, quarter) in enumerate(zip(entries, quarters(entries), strict=True)):
        if at % parts != part:
            continue
        rng = np.random.default_rng([seed, at])
        style = entry["style"]
        own = lanes(features, quarter.area, STREETS if style != "town" else beijing.LANES, half=STREET if style in ("lilong", "garden", "hong") else 2.2)
        ground = shapely.union_all([closed, own])
        if style in ("lilong", "garden"):
            made = terraces(quarter, ground, order, rng, garden=style == "garden", gardens=geography["gardens"])
        else:
            quarter.lot = entry.get("lot", LOTS[style])

            def build(q: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, style: str = style) -> Building:
                return house(style, shape, start, cleared(q, end, rng), rng)

            made = laid_out([quarter], ground, geography["gardens"], build, turns=TURNS if style == "town" else (), rng=rng, lot=max(quarter.lot, 100),
                            block=max(1500.0, quarter.lot * 2.5), lasts=LASTS if style != "shanty" else (12, 30), ranks=order, gap=2.6 if style == "shanty" else None)
        out += made
        for year in entry.get("ruins", []):
            out += burned(made, year, rng)
    return out


def cleared(quarter: Quarter, end: int, rng: np.random.Generator) -> int:
    """Old houses that the last level still counts went one by one as the city was rebuilt, if no building of today took
    their ground before."""
    return int(rng.triangular(1985, 1998, 2014)) if end >= quarter.years[-1] and quarter.shares[-1] > 0 else end


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "town":
        return hangzhou.house("town", shape, start, end, rng)
    if style == "shanty":
        return roofed(Building(shape, "hut", rng.uniform(1.9, 2.8), start, end, seed=seed), 0.7)
    if style == "works":
        # Sheds of brick, some with an upper floor or two.
        return roofed(Building(shape, "redbrick" if throw < 0.6 else "hall", rng.uniform(6, 9) if throw < 0.7 else rng.uniform(11, 16), start, end, seed=seed), 0.35)
    if style == "hong":
        # The first offices were villas behind verandas. From about 1870 they were of brick, and from about 1905 of stone.
        yard = clean(shape.buffer(-4, join_style="mitre"), 0.6) if start < 1870 else None
        if yard is not None and yard.area > 150:
            return roofed(Building(yard, "villa", rng.uniform(8, 11), start, end, seed=seed), 0.4)
        if start < 1905:
            return roofed(Building(shape, "victorian" if throw < 0.6 else "shikumen", rng.uniform(10, 15), start, end, seed=seed), 0.45)
        return Building(shape, "portland" if throw < 0.6 else "neoclassical", rng.uniform(15, 27), start, end, seed=seed)
    if style == "garden":
        return roofed(Building(shape, "villa", rng.uniform(7, 10.5), start, end, seed=seed, paved=False), 0.6)
    raise ValueError(f"no house of the style {style}")


def terraces(quarter: Quarter, closed: BaseGeometry, order, rng: np.random.Generator, *, garden: bool, gardens: list[dict]) -> list[Building]:
    """Rows of narrow houses along lanes, block by block. In a `garden` quarter about half of the blocks hold villas instead."""
    blocks: list[shapely.Polygon] = []
    for piece in place.polygons(quarter.area.difference(closed)):
        blocks += [p for p in (halves(piece, ESTATE, 5.0, rng) if piece.area > BLOCK else [piece]) if p.area > SMALLEST]
    parks = [(place.year(g["from"]), place.year(g["to"]), place.area(g["area"])) for g in gardens]
    out: list[Building] = []
    for block, rank in zip(blocks, order(quarter, blocks, rng).tolist(), strict=True):
        villas = garden and rng.random() < 0.5
        shapes = list(_villas(block, rng) if villas else rows(block, rng))
        for start, end in quarter.spans(rank, rng):
            for made, gone, park in parks:
                if park.intersection(block).area > 0.4 * block.area:
                    start, end = (gone, end) if start >= made else (start, min(end, made))
            end = cleared(quarter, end, rng)
            while end - start >= 4:
                until = min(end, start + int(rng.integers(*TERRACE_LASTS))) if end - start > TERRACE_LASTS[1] else end
                high = rng.uniform(9.2, 10.6) if start >= TALLER and rng.random() < 0.4 else rng.uniform(6.3, 7.6)
                for shape in shapes:
                    seed = int(rng.integers(1, 32000))
                    if villas:
                        out.append(house("garden", shape, start, until, rng))
                    else:
                        out.append(roofed(Building(shape, "shikumen", high + rng.uniform(-0.3, 0.3), start, until, seed=seed), 0.55))
                start = until
    return out


def _villas(block: shapely.Polygon, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    """A villa in the middle of each lot, with its garden around it."""
    for lot in halves(block, LOTS["garden"], 0.0, rng):
        box = box_around(lot)
        middle = lot.representative_point()
        along = box[1] - box[0]
        turn = float(np.degrees(np.arctan2(along[0], along[1])))
        shape = place.rectangle(middle.x, middle.y, rng.uniform(10, 14), rng.uniform(13, 18), turn)
        if lot.buffer(1).contains(shape):
            yield shapely.geometry.polygon.orient(shape)


def rows(block: shapely.Polygon, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    """The houses of one block: shops around its edge, and behind them terraces that face south across narrow lanes, with
    one wider lane through their middle."""
    box = box_around(block)
    sides = (box[1] - box[0], box[2] - box[1])
    along = max(sides, key=lambda v: abs(v[0]) / max(np.hypot(*v), 1e-9))
    along = along / np.hypot(*along) * (1 if along[0] > 0 else -1)
    across = np.array([-along[1], along[0]])
    inner = block.buffer(-(SHOP + BEHIND), join_style="mitre")
    edge = block.difference(block.buffer(-SHOP, join_style="mitre")) if inner.area > 500 else shapely.Polygon()
    centre = np.array(block.centroid.coords[0])
    points = shapely.get_coordinates(block) - centre
    (u0, v0), (u1, v1) = ((points @ np.column_stack([along, across])).min(axis=0), (points @ np.column_stack([along, across])).max(axis=0))

    def strip(ua: float, ub: float, va: float, vb: float) -> shapely.Polygon:
        return shapely.Polygon([centre + along * u + across * v for u, v in ((ua, va), (ub, va), (ub, vb), (ua, vb))])

    long, deep = rng.uniform(*LONG), rng.uniform(*DEEP)
    pitch = deep + rng.uniform(*LANE)
    count = max(1, round((u1 - u0) / long))
    cuts = np.linspace(u0, u1, count + 1)
    if not edge.is_empty:
        # Shops in groups of a few, cut square to the longer side they stand on.
        many = max(2, round((v1 - v0) / 24))
        steps = np.linspace(v0, v1, many + 1)
        for a, b in zip(cuts, cuts[1:], strict=False):
            for c, d in zip(steps, steps[1:], strict=False):
                for part in place.polygons(strip(a, b, c, d).intersection(edge)):
                    yield from _house(part, 45)
    ground = inner if not edge.is_empty else block
    if ground.is_empty:
        return
    main = cuts[len(cuts) // 2] if count > 1 else None
    for low in np.arange(v0 + (SHOP + BEHIND if not edge.is_empty else 0.0), v1, pitch):
        for a, b in zip(cuts, cuts[1:], strict=False):
            left = a + (2.4 if main is not None and a == main else 0.5)
            right = b - (2.4 if main is not None and b == main else 0.5)
            for part in place.polygons(strip(left, right, low, low + deep).intersection(ground)):
                yield from _house(part, 60)


def _house(shape: shapely.Polygon, smallest: float) -> Iterator[shapely.Polygon]:
    outline = clean(shape, 0.7)
    if outline is not None and outline.area > smallest and 4 * np.pi * outline.area / outline.length**2 > 0.2:
        yield outline


def burned(made: list[Building], year: int, rng: np.random.Generator) -> list[Building]:
    """Walls without roofs for a few years where houses ended in a fire of that year."""
    return [Building(b.shape, "ruin", rng.uniform(2.0, 4.0), b.end, b.end + int(rng.integers(*RUINED)), seed=b.seed)
            for b in made if year <= b.end <= year + 1 and rng.random() < LEFT]


villages = hangzhou.villages


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farms among the fields of rice and cotton."""
    return [hangzhou.house("town", f.shape, f.start, f.end, rng) for rng in [np.random.default_rng(1138)] for f in farms(water, near, FARMS, seed=1304)]
