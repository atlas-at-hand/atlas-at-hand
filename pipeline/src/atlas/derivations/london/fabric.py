"""The houses of London before today's: in rows along today's streets, from the year the town reached a place.

Most streets of the old city and of its Georgian and Victorian quarters still run where they did, so the houses before
today's stand along them here. That is an assumption, and the houses' sizes and years are estimates. Streets that were
cut later are left out until their year, and streets.py adds those that are gone. Before the 10th century, and in the
villages, city/quarters.py lays out lots.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, box_around, courtyard, halves
from atlas.derivations.city.quarters import Quarter, laid_out, quarters, streets
from atlas.derivations.london.streets import HALF, NARROW, OPEN, RULE, Street, by_rule, gone
from atlas.importers.osm import Feature

# Metres along the street and behind it: of a house where the town is oldest, beside it, and of a piece of terrace farther out.
OLD, NEAR, FAR = (6.6, 12.5), (8.0, 11.5), (28.0, 9.5)
# Blocks are between these sizes in square metres. Larger ones are fields, railways and parks, and only their edges get houses.
SMALLEST = 160
# The back yards of the old town filled up with houses too.
YARD = (135, 0.6)
# Londinium ended with the Romans, and Lundenwic when its people moved behind the walls.
TURNS = (410, 886)
TIMBER, BRICK = (110, 260), (120, 280)


def early(geography: dict, closed: BaseGeometry, seed: int = 47) -> list[Building]:
    """Londinium, Southwark beside it, and Lundenwic."""
    ground = shapely.union_all([streets(geography, until=700), closed])
    return laid_out(quarters(geography["early"], lot=260), ground, [], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=260, block=3200, lasts=(60, 150))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw = rng.random()
    if start > 500:
        kind, height = ("hut", rng.uniform(3, 4.5)) if throw < 0.8 else ("timbered", rng.uniform(4, 5.5))
    elif start < 70:
        kind, height = "timbered", rng.uniform(3.5, 6)
    elif throw < 0.3:
        kind, height, shape = "domus", rng.uniform(4.5, 7), courtyard(shape, 5)
    else:
        kind, height = ("timbered" if throw < 0.65 else "house"), rng.uniform(4, 7)
    return roofed(Building(part(shape, rng) if kind != "domus" else shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.9 if start > 500 else 0.5)


def part(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """The house on a lot, with a yard behind it."""
    pieces = list(halves(shape, shape.area * 0.6, 0.0, rng))
    return shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape


def blocks(streets_: list[Street], geography: dict, closed: BaseGeometry, kept: list[BaseGeometry]) -> tuple[list[shapely.Polygon], list[shapely.LineString]]:
    """The land between the streets of the town of 1897, and the streets by rule through what today's map leaves too large.

    `kept` is what those streets go around: old houses that still stand, parks, railways and landmarks.
    """
    grown = shapely.union_all([place.area(a) for entry in geography["growth"] for a in entry["areas"]])
    strips = [s.line.buffer(s.half, quad_segs=2) for s in streets_]
    ruled = list(lost(geography))
    strips += [line.buffer(5, quad_segs=2) for line in ruled]
    strips += [line.buffer(entry["width"] / 2 + 1, quad_segs=2) for entry, line in gone(geography)]
    ground = shapely.union_all([streets(geography, until=1900), closed, *strips])
    tree, out = shapely.STRtree(kept), []
    for block in place.polygons(grown.difference(ground)):
        if block.area <= SMALLEST:
            continue
        cuts = by_rule(block, shapely.union_all([kept[i] for i in tree.query(block, predicate="intersects")])) if block.area > OPEN else []
        ruled += cuts
        parts = place.polygons(block.difference(shapely.union_all([c.buffer(RULE, quad_segs=2) for c in cuts]))) if cuts else [block]
        out += [p for p in parts if p.area > SMALLEST]
    return out, ruled


def blocks_today(features: list[Feature], geography: dict, closed: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets, without those that were cut later, in a town with no list of the streets it lost."""
    later = {entry["street"] for entry in geography["opened"]}
    grown = shapely.union_all([place.area(a) for entry in geography["growth"] for a in entry["areas"]])
    old = prep(until_1560(geography))
    strips = [line.buffer(5, quad_segs=2) for line in lost(geography)]
    for f in features:
        half = HALF.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("name") in later or f.tags.get("tunnel"):
            continue
        line = place.plane(f.shape)
        if line.length > 6:
            strips.append(line.buffer(half * (NARROW if old.contains(line.centroid) else 1), quad_segs=2))
    ground = shapely.union_all([streets(geography, until=1900), closed, *strips])
    return [p for p in place.polygons(grown.difference(ground)) if p.area > SMALLEST]


def until_1560(geography: dict) -> BaseGeometry:
    return shapely.union_all([place.area(a) for entry in geography["growth"] if place.year(entry["year"]) <= 1560 for a in entry["areas"]])


def lost(geography: dict) -> Iterator[shapely.LineString]:
    """Streets by rule, where a park or a large new building took the place of a whole quarter."""
    for area in geography["lost"]["areas"]:
        shape = place.area(area)
        corners = box_around(shape)
        a, b = corners[1] - corners[0], corners[3] - corners[0]
        if np.hypot(*a) < np.hypot(*b):
            a, b = b, a
        count = max(1, round(float(np.hypot(*b)) / 42))
        for i in range(count + 1):
            start = corners[0] + b * i / count
            yield from (p for p in shapely.get_parts(shapely.LineString([start, start + a]).intersection(shape)) if p.length > 10)


def rows(block: shapely.Polygon, wide: float, deep: float, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    """Houses side by side along the edge of a block."""
    edge = shapely.geometry.polygon.orient(shapely.Polygon(block.exterior).simplify(2.0))
    if edge.is_empty or edge.geom_type != "Polygon":
        return
    deep = min(deep, edge.area / edge.length * 0.9)
    if deep < 4:
        return
    inside = prep(edge.buffer(0.6))
    holes = prep(shapely.union_all([shapely.Polygon(r) for r in block.interiors])) if block.interiors else None
    ring = np.array(edge.exterior.coords)
    for a, b in zip(ring, ring[1:], strict=False):
        along = b - a
        length = float(np.hypot(*along))
        # The first metres belong to the house on the corner, at the end of the side before.
        free = length - deep
        if free < min(wide, 5.0) * 0.8:
            continue
        along /= length
        inward = np.array([-along[1], along[0]])
        count = max(1, round(free / wide))
        cuts = deep + np.concatenate([[0], np.cumsum(rng.uniform(0.75, 1.25, count))])
        cuts = deep + (cuts - deep) * free / (cuts[-1] - deep)
        for s, e in zip(cuts, cuts[1:], strict=False):
            back = deep * rng.uniform(0.86, 1.0)
            p, q = a + along * s, a + along * e
            shape = shapely.Polygon([p, q, q + inward * back, p + inward * back])
            if inside.contains(shape) and not (holes and holes.intersects(shape)):
                yield shape


def lined(land: list[shapely.Polygon], geography: dict, green: BaseGeometry, seed: int = 1066) -> list[Building]:
    """The houses of the town from the 10th century on, along the edges of its blocks, until something later needs their ground."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=40)
    last = place.year(geography["growth"][-1]["year"])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    burned, fire = prep(place.area(geography["burned"]["area"])), place.year(geography["burned"]["from"])
    parks = prep(green.difference(shapely.union_all([place.area(a) for a in geography["lost"]["areas"]])))
    out: list[Building] = []
    for block in land:
        middle = block.representative_point()
        first = growth.year(middle) or last
        away = float(np.hypot(middle.x, middle.y))
        size = OLD if first < 1600 else NEAR if away < 3000 else FAR
        shapes = list(rows(block, *size, rng))
        if first < 1700 and away < 3600 and block.area < 40_000:
            inner = block.buffer(-size[1] - 1.5)
            shapes += [s for p in place.polygons(inner) for s in _yards(p, rng)]
        own = int(rng.integers(-10, 25))
        for shape in shapes:
            at = shape.centroid
            if parks.contains(at):
                continue
            # A terrace went up in one go, and the old town house by house.
            reached = growth.year(at) or last
            start = max(reached, TURNS[1] - 2) if reached < 1680 else min(max(reached, first + own), last)
            for opened, ended, garden in gardens:
                if opened < start + 60 and ended > start and garden.contains(at):
                    start = ended + int(rng.integers(0, 30))
            out += _lot(shape, start, fire if burned.contains(at) else None, away, rng)
    return out


def _yards(shape: shapely.Polygon, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    for piece in halves(shape, YARD[0], 0.8, rng):
        if rng.random() < YARD[1]:
            outline = clean(piece, 0.8)
            if outline is not None and outline.area > 30:
                yield outline


def _lot(shape: shapely.Polygon, start: int, fire: int | None, away: float, rng: np.random.Generator) -> Iterator[Building]:
    """One house after another on a lot, up to one that stands until today's buildings replace it."""
    while start < place.NOW:
        lasts = int(rng.integers(*(TIMBER if start < 1667 else BRICK)))
        end = start + lasts if start < 1780 else place.NOW
        if fire and start < fire:
            end = min(end, fire) if end < fire - 12 else fire
        if end - start >= 10 and end > start:
            yield _house(shape, start, end, away, rng)
        start = fire + 1 + int(rng.triangular(0, 1, 9)) if end == fire else end


def _house(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator) -> Building:
    centre = away < 2200
    if start < 1150:
        kind, height, pitch = ("hut" if rng.random() < 0.45 else "timbered"), rng.uniform(3, 6), 1.0
    elif start < 1667:
        kind, height, pitch = "timbered", rng.uniform(5, 8.5) if start < 1500 or not centre else rng.uniform(7, 12), 1.2
    elif start < 1840:
        kind, height, pitch = "georgian", rng.uniform(8.5, 13) if away < 3200 else rng.uniform(6.5, 9.5), 0.6
    else:
        kind, height, pitch = "victorian", rng.uniform(11, 16) if centre else rng.uniform(6.5, 10), 0.6
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def bombed(old: list[Building], new: list[Building], geography: dict, seed: int = 1940) -> list[Building]:
    """Houses in the areas that bombs cleared are gone from 1941 on, where nothing from before the war stands today.

    Of the houses that stand today, those that an area got after the war need no change.
    """
    rng = np.random.default_rng(seed)
    areas = [prep(place.area(b["area"])) for b in geography["bombed"]]
    before = prep(shapely.union_all([b.shape for b in new if b.start < 1940 and any(a.contains(b.shape.centroid) for a in areas)]))
    for b in old:
        if b.end > 1941 and any(a.contains(b.shape.centroid) for a in areas) and not before.contains(b.shape.centroid):
            b.end = 1941 if rng.random() < 0.9 else b.end
    return [b for b in old if b.end - b.start >= 4]


def after_fire(standing: list[Building], geography: dict, seed: int = 1667) -> None:
    """Today's houses inside the burned city are from after the fire, even those a map or a list gives an older year."""
    rng = np.random.default_rng(seed)
    burned, fire = prep(place.area(geography["burned"]["area"])), place.year(geography["burned"]["from"])
    for b in standing:
        if b.start <= fire + 1 and burned.contains(b.shape.centroid):
            b.start = fire + int(rng.integers(2, 40))
