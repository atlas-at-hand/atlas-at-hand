"""The streets of London before today's: those that still run where they did, those that are gone, and rules where nobody drew them.

Slum clearance, bombs and estates took away many small streets, so today's map has blocks of ten hectares where terraces
stood. Such a block gets streets by rule, cut across its longer side until its parts are the size of a block of
terraces. They are estimates: a sign of a built-up place, not of a street that is known to have run there.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth, box_around
from atlas.importers.osm import Feature

# Half the width between the houses, in metres. In the City they were narrower.
HALF = {"trunk": 9, "primary": 8.5, "secondary": 7.5, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4, "pedestrian": 4.5}
NARROW = 0.72
# The strip on the ground leaves this share of the space between the houses for the pavements.
CARRIAGEWAY = 0.72
# Streets with these names are of the 20th century.
YOUNG = (" Close", " Drive")
# A block of terraces is at most this long and wide in metres. Land that holds no old house and is larger than OPEN gets streets by rule.
LONG, WIDE, OPEN = 125, 62, 5000
RULE = 4.2
# How far from an old house that still stands no street by rule runs, and how far one goes on to meet the next street.
CLEAR, REACH = 13, 45
SHORTEST = 28
# The small streets are drawn until asphalt covered them and the pavements alike.
LAST = 1960
# Farther than this from the middle, in metres, only the houses show where they run: the strips would double the index.
DRAWN = 6000


@dataclass(frozen=True)
class Street:
    name: str
    line: shapely.LineString
    half: float


def standing(features: list[Feature], geography: dict, old: BaseGeometry) -> list[Street]:
    """Today's streets that are older than the 20th century, as far as anyone can tell. `old` is the town of 1560."""
    later = {entry["street"] for entry in geography["opened"]} | set(geography["young"])
    shapely.prepare(old)
    out = []
    for f in features:
        half, name = HALF.get(f.tags.get("highway", "")), f.tags.get("name", "")
        if half is None or f.shape.geom_type != "LineString" or name in later or name.endswith(YOUNG) or f.tags.get("tunnel"):
            continue
        line = place.plane(f.shape)
        if line.length > 6:
            out.append(Street(name, line, half * (NARROW if old.contains(line.centroid) else 1)))
    return out


def by_rule(block: shapely.Polygon, kept: BaseGeometry) -> list[shapely.LineString]:
    """Streets through the part of a block that lies clear of `kept`: old houses that still stand, parks, railways and landmarks."""
    free = block.difference(kept)
    # Strips too narrow for a street with a row of houses are left as yards.
    free = free.buffer(-12, quad_segs=1).buffer(12, quad_segs=1).intersection(free)
    around, walls = block.buffer(6), kept.buffer(3 - CLEAR)
    return [line for piece in place.polygons(free) if piece.area > OPEN for cut in _cuts(piece) for line in _meeting(cut, around, walls)]


def _cuts(piece: shapely.Polygon) -> Iterator[shapely.LineString]:
    waiting = [piece]
    while waiting:
        piece = waiting.pop()
        box = box_around(piece)
        a, b = box[1] - box[0], box[3] - box[0]
        if np.hypot(*a) < np.hypot(*b):
            a, b = b, a
        long, wide = float(np.hypot(*a)), float(np.hypot(*b))
        if long <= LONG and wide <= WIDE:
            continue
        # Across the longer side, or along it where the piece is only too wide.
        along, across = (a, b) if long > LONG else (b, a)
        corner = box[0] if np.hypot(*(box[0] + a + b - box[2])) < 1 else box[2] - a - b
        start = corner + along / 2
        cut = shapely.LineString([start - across * 0.01, start + across * 1.01])
        parts = [p for p in shapely.get_parts(cut.intersection(piece)) if p.geom_type == "LineString" and p.length > SHORTEST]
        if not parts:
            continue
        yield from parts
        halves = place.polygons(piece.difference(cut.buffer(RULE, cap_style="flat")))
        waiting += [p for p in halves if p.area > OPEN * 0.6 and p.area < piece.area * 0.98]


def _meeting(cut: shapely.LineString, around: BaseGeometry, walls: BaseGeometry) -> list[shapely.LineString]:
    """A cut that goes on to the street around the block, where no old house is in its way."""
    (ax, ay), (bx, by) = cut.coords[0], cut.coords[-1]
    dx, dy = (bx - ax) / cut.length * REACH, (by - ay) / cut.length * REACH
    longer = shapely.LineString([(ax - dx, ay - dy), (bx + dx, by + dy)]).intersection(around).difference(walls)
    middle = cut.interpolate(0.5, normalized=True)
    return [p for p in shapely.get_parts(longer) if p.geom_type == "LineString" and p.length > SHORTEST and p.distance(middle) < 1]


def gone(geography: dict) -> list[tuple[dict, shapely.LineString]]:
    """The streets that are gone, drawn by hand."""
    return [(entry, place.line(entry["points"])) for entry in geography["gone"]]


def drawn(streets: list[Street], ruled: list[shapely.LineString], houses: list[Building], geography: dict, growth: Growth, water: BaseGeometry, seed: int = 1888) -> list[dict]:
    """The strips on the ground of all these streets, each from the year that the town reached it.

    A street has one year from end to end. `houses` are today's: a street by rule ends when the first of them stands in it.
    """
    rng = np.random.default_rng(seed)
    # The old main roads are drawn by hand, with widths of their own.
    main = {name if isinstance(name, str) else name[0] for entry in geography["streets"] for name in entry.get("names", [])}
    named: dict[tuple[str, float], list] = {}
    for street in streets:
        if street.name not in main:
            named.setdefault((street.name, street.half), []).append(street.line)
    out = []

    def add(line: shapely.LineString, half: float, start: int | None, end: int) -> None:
        if start is None or end - start < 10 or np.hypot(*line.interpolate(0.5, normalized=True).coords[0]) > DRAWN:
            return
        for piece in shapely.get_parts(line.difference(water) if line.intersects(water) else line):
            if piece.length > 12:
                out.append({"from": start, "to": end, "width": round(2 * half * CARRIAGEWAY, 1), "surface": "stone", "points": np.round(np.array(piece.simplify(2.0).coords)).astype(int).tolist()})

    for (_, half), lines in sorted(named.items()):
        # Streets of one name in several parts of the town are streets of their own.
        areas = place.polygons(shapely.union_all(shapely.buffer(lines, 60, quad_segs=1)))
        mine = shapely.STRtree(areas).query([line.interpolate(0.5, normalized=True) for line in lines], predicate="intersects")
        for i in np.unique(mine[1]):
            pieces = shapely.get_parts(shapely.line_merge(shapely.union_all([lines[j] for j in mine[0][mine[1] == i]]))).tolist()
            middle = max(pieces, key=lambda p: p.length).interpolate(0.5, normalized=True)
            start = growth.year(middle, rng)
            for piece in pieces:
                add(piece, half, start and max(start, 886), LAST)
    tree, starts = shapely.STRtree([h.shape for h in houses]), np.array([h.start for h in houses])
    for line in ruled:
        start = growth.year(line.interpolate(0.5, normalized=True), rng)
        built = starts[tree.query(line.buffer(RULE * 0.6, cap_style="flat"), predicate="intersects")]
        built = built[built > (start or 0)]
        add(line, RULE, start and max(start, 886), min(LAST, int(built.min()) if len(built) else LAST))
    for entry, line in gone(geography):
        out.append({"from": place.year(entry["from"]), "to": place.year(entry["to"]), "width": entry["width"], "surface": "stone", "points": np.round(np.array(line.coords), 1).tolist()})
    return out
