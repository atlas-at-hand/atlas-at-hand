"""The streets, country roads, streams and bridges of Oxford that OpenStreetMap still has, with the years they were used.

content/oxford/geography.yaml names them. The narrow arms of the rivers are drawn as strips of water, because the map's
water is too coarse to show them.
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.budapest.bridges import spans
from atlas.derivations.city import landmarks, place
from atlas.derivations.city.lots import box_around
from atlas.importers.osm import Feature

# Streets have stones instead of trodden gravel from the first year on, and asphalt from the second.
STONES, ASPHALT = 1300, 1900
# Country roads of the map count as old, and are earth from the first year until the second, when today's roads begin.
LANES = (1200, 1880)
COUNTRY = {"primary", "secondary", "tertiary", "unclassified"}
# The small streets of the suburbs, which today.ways leaves out.
HOMES = {"residential", "unclassified", "living_street"}
# Roads of the 20th century, by a part of their name.
MODERN = ("By-pass", "Bypass", "Ring Road")
# How high the deck of a bridge lies over the water at least, in metres, over a small river and on a road of the 20th century.
DECKS = (3.2, 6.0)
# Lawns between buildings: square metres, how much of the rectangle around one it fills at least, how far from the middle of the
# town they lie at most, and from when on courts had grass instead of trodden earth, which is an estimate. Grass is a lawn if a building stands this near.
LAWNS, FILLED, NEAR, MOWN, BESIDE = (120, 7000), 0.72, 1500, 1650, 20
# The width of a bridge in metres by the class of its road.
WIDTHS = {"motorway": 13, "trunk": 13, "primary": 12, "secondary": 11, "tertiary": 9, "unclassified": 7, "residential": 7}


def _strip(points: shapely.LineString, start: int, end: int, width: float, surface: str, every: float = 60) -> dict:
    """A line of the city's files, with a point at least every so many metres, where it takes the height of the ground."""
    return {"from": start, "to": end, "width": width, "surface": surface, "points": np.round(np.array(points.simplify(0.8).segmentize(every).coords), 1).tolist()}


def _joined(pieces: Iterable[shapely.Geometry], shortest: float = 8) -> list[shapely.LineString]:
    whole = shapely.union_all(list(pieces))
    if whole.is_empty:
        return []
    merged = shapely.line_merge(whole) if whole.geom_type == "MultiLineString" else whole
    return [p for p in shapely.get_parts(merged) if p.geom_type == "LineString" and p.length >= shortest]


def _lines(features: list[Feature], key: str) -> list[tuple[Feature, shapely.LineString]]:
    """The lines with a tag, on the city's plane and inside its ground."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    found = [(f, place.plane(f.shape).intersection(window)) for f in features if key in f.tags and f.shape.geom_type == "LineString"]
    return [(f, shape) for f, shape in found if not shape.is_empty]


def streams(geography: dict, features: list[Feature], water: shapely.Geometry) -> list[dict]:
    """The arms too narrow for the water of the map, where no wide water lies."""
    lines = [(f.tags.get("name"), shape) for f, shape in _lines(features, "waterway") if not f.tags.get("tunnel")]
    out, wide = [], water.buffer(-5)
    for entry in geography["streams"]:
        if "points" in entry:
            pieces = [place.line(entry["points"])]
        else:
            pieces = [shape for name, shape in lines if name in entry["names"]]
            if missing := set(entry["names"]) - {name for name, _ in lines}:
                raise ValueError(f"OpenStreetMap has no stream {', '.join(sorted(missing))}")
        start, end = place.year(entry.get("from", place.here().first)), place.year(entry.get("to", "now"))
        # Each strip reaches a little into the wide water, whose banks fade.
        out += [_strip(p, start, end, entry["width"], "stream") for p in _joined([shapely.union_all(pieces).difference(wide)])]
    return out


def named(geography: dict, features: list[Feature], water: shapely.Geometry) -> tuple[list[dict], set[str]]:
    """The streets of the town and the by-passes with a year of their own, and the numbers of the ways that they are."""
    middle = shapely.Point(place.spot(geography["streets_at"]))
    near, far = {}, {}
    for held, out in ((geography["streets_since"], near), (geography["roads_since"], far)):
        for year, entries in held.items():
            out.update({name: (year, width) for name, width in entries.items()})
    pieces: dict[str, list] = {}
    taken = set()
    for f, shape in _lines(features, "highway"):
        name = f.tags.get("name", "")
        if (name in near and shape.distance(middle) < geography["streets_near"]) or name in far:
            taken.add(f.id)
            pieces.setdefault(name, []).append(shape)
    if missing := (near.keys() | far.keys()) - pieces.keys():
        raise ValueError(f"OpenStreetMap has no street {', '.join(sorted(missing))}")
    out = []
    for name, shapes in pieces.items():
        start, width = far.get(name) or near[name]
        for piece in _joined([shapely.union_all(shapes).difference(water)]):
            for first, last, surface in ((0, STONES, "earth"), (STONES, ASPHALT, "stone"), (ASPHALT, place.NOW, "asphalt")):
                if start < last:
                    out.append(_strip(piece, max(start, first), last, width, surface, every=20))
    return out, taken


def lanes(geography: dict, features: list[Feature], taken: set[str], suburbs: shapely.Geometry, water: shapely.Geometry) -> tuple[list[dict], set[str]]:
    """The country roads of today outside the suburbs, and the old roads through them, as tracks of earth, and the numbers of the ways that they are."""
    old = set(geography["old_roads"])
    shapely.prepare(suburbs)
    pieces, found = [], set()
    for f, shape in _lines(features, "highway"):
        name = f.tags.get("name", "")
        if f.id in taken or any(m in name for m in MODERN) or f.tags.get("junction"):
            continue
        if name in old or (f.tags["highway"] in COUNTRY and not suburbs.intersects(shape)):
            pieces.append(shape)
            found.add(f.id)
    return [_strip(p, *LANES, 4, "earth") for p in _joined([shapely.union_all(pieces).difference(water)], 60)], found


def homes(features: list[Feature], taken: set[str], country: set[str], old_town: shapely.Geometry, built: cKDTree, starts: np.ndarray, water: shapely.Geometry) -> list[dict]:
    """The small streets of the suburbs, each from when most of the houses along it stood, and the small roads that are country roads still."""
    found: dict[int, list] = {}
    for f, shape in _lines(features, "highway"):
        if f.tags["highway"] not in HOMES or f.id in taken or f.tags.get("tunnel"):
            continue
        middle = shape.interpolate(0.5, normalized=True)
        if old_town.contains(middle):
            continue
        _, near = built.query([middle.x, middle.y], k=10)
        year = LANES[1] if f.id in country else int(np.quantile(starts[near], 0.3))
        found.setdefault(max(year, 1825) // 5 * 5, []).append(shape)
    return [_strip(piece, year, place.NOW, 5.5, "asphalt") for year, pieces in sorted(found.items()) for piece in _joined([shapely.union_all(pieces).difference(water)], 15)]


def _longer(line: shapely.LineString, by: float) -> shapely.LineString:
    """A line that goes on straight at both ends, so that a bridge meets its road on the bank."""
    points = np.array(line.coords)
    first, last = points[0] - points[1], points[-1] - points[-2]
    return shapely.LineString([points[0] + first / np.hypot(*first) * by, *points, points[-1] + last / np.hypot(*last) * by])


def bridges(geography: dict, features: list[Feature], heights, river: shapely.Geometry) -> list[dict]:
    """The bridges written by hand, and today's over the rivers with their years, as wide as their roads."""
    years = geography["bridge_years"]
    found: dict[tuple[str, bool], list] = {}
    for f, shape in _lines(features, "bridge"):
        rail, kind = f.tags.get("railway") == "rail", f.tags.get("highway")
        if (rail or kind in WIDTHS or f.id in years) and shape.intersects(river):
            found.setdefault((f.id if f.id in years else f.tags.get("bridge:name") or f.tags.get("name") or f.id, rail), []).append((shape, 6 if rail else WIDTHS.get(kind, 3)))
    entries = list(geography["bridges"])
    for (name, rail), pieces in sorted(found.items()):
        for line in _joined([shape for shape, _ in pieces], 25):
            whole = _longer(line, 9)
            along = shapely.get_coordinates(whole.segmentize(6))
            ground = heights.at(along[:, 0], along[:, 1])
            # The deck is level, so it also has to clear the higher bank.
            bank = min(float(max(ground[0], ground[-1]) - ground.min()) + 0.4, 8.0)
            for start, end in spans(years.get(name, geography["railway"] if rail else 1960)):
                entries.append({"name": name, "from": start, "to": end, "width": geography["bridge_widths"].get(name) or max(w for _, w in pieces), "shape": whole,
                                "clear": max(DECKS[start >= 1935 or rail], bank),
                                "surface": "concrete" if start > 1900 else "tuff", "span": 30 if start > 1840 else 10})
    for entry in entries:
        entry.setdefault("clear", DECKS[0])
    found_lines = landmarks.lines({"walls": [], "aqueducts": [], "bridges": entries, "bridge_years": {}}, features, heights, river)
    return [{**line, "deck": "road"} for line in found_lines]


def lawns(geography: dict, features: list[Feature], land: list[tuple[shapely.Geometry, int, int]]) -> list[dict]:
    """The grass in the courts and gardens of the colleges, each a strip as wide as the rectangle around it. A lawn begins when two of
    today's buildings stood beside it and the last thing that stood on it was gone. `land` has areas with the years in which
    something stood there."""
    x, y = place.spot(geography["streets_at"])
    tree = shapely.STRtree([shape for shape, _, _ in land])
    out, seen = [], set()
    for f in features:
        if f.tags.get("landuse") != "grass" or f.id in seen or not f.shape.geom_type.endswith("Polygon"):
            continue
        seen.add(f.id)
        shape = place.plane(f.shape)
        if not LAWNS[0] < shape.area < LAWNS[1] or shape.distance(shapely.Point(x, y)) > NEAR:
            continue
        corners = box_around(shapely.Polygon(max(shapely.get_parts(shape), key=lambda p: p.area).exterior))
        sides = np.hypot(*(corners[1] - corners[0])), np.hypot(*(corners[2] - corners[1]))
        if shape.area < FILLED * sides[0] * sides[1]:
            continue
        beside = sorted(first for _, first, last in (land[i] for i in tree.query(shape, predicate="dwithin", distance=BESIDE)) if last >= place.NOW)
        if len(beside) < 2:
            continue
        start = max(MOWN, beside[1])
        for i in tree.query(shape, predicate="intersects"):
            over, _, end = land[i]
            if over.intersection(shape).area > 0.06 * shape.area:
                start = max(start, end)
        if start >= place.NOW:
            continue
        # Along the longer side.
        a, b, c, d = corners if sides[0] >= sides[1] else np.roll(corners, 1, axis=0)
        out.append({"from": int(start), "to": place.NOW, "width": round(float(min(sides)), 1), "surface": "grass",
                    "points": np.round([(a + d) / 2, (b + c) / 2], 1).tolist()})
    return out
