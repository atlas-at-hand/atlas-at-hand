"""The lesser monuments of Bagan, more than a thousand temples, pagodas and monasteries of brick, from the outlines OpenStreetMap draws of them.

OpenStreetMap maps some 1,450 monuments on the plain. Most are buildings tagged as ruins or places of worship. Others have no tag but
`building`, and count when they lie inside the `zone` of the geography away from houses (`found`). Some two hundred more are points without
an outline (points.py), and get a square of a common size. Which of them is a temple and which a
pagoda is on the map for a few only, so the shape decides: a round one is a pagoda, a long one a monastery, and of the square ones chance
makes two in five a pagoda. Each is made of simple buildings one over the other (city/buildings.py):

- a temple (gu): its body, two terraces, and a tower that comes to a point;
- a pagoda (zedi): two or three terraces, a round bell and a point;
- a monastery (kyaung): thick walls under a flat roof, which lie open later.

Nobody has published the year of each under terms that the atlas can use, so all but those with a `date_start` on the map get one by rule from the
part of the plain they stand in (`ages`). They stand white under stucco until some time after 1350, then in bare brick. The points of half of them
fell in the centuries after the kings, many of these were built again between 1975 and 2008, and one in six lost its point in the earthquake
of 24 August 2016 for a few years. Which ones is chance. `lost` more small ones, laid out by rule among the known ones, stand for the thousands
that are gone. None of them is evidence of a monument in its place.

The famous ones are landmarks of their own (content/bagan/landmarks.yaml), which these give way to.
"""

from __future__ import annotations

import re

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import FLAT, HIP, Building, clean
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import dice
from atlas.importers.osm import Feature

# Square metres: smaller scraps are left out, and larger outlines are whole compounds.
SCRAP, COMPOUND = 5.0, 2600.0
# An outline without a tag counts with fewer than CROWD others and fewer than HOUSES houses of today within NEAR metres.
NEAR, CROWD, HOUSES = 70.0, 12, 3
# The stucco falls off between these years, most often at the middle one, and the points of FALLEN of them between the next.
BARE, TOPPLED, FALLEN = (1350, 1520, 1750), (1330, 1650, 1900), 0.5
# Of those that fell this share was built again, most of them after 1995.
AGAIN, REBUILT = 0.75, (1975, 1998, 2008)
QUAKE, SHAKEN, MENDED = 2016, 0.17, (2018, 2025)
# This share was built or rebuilt whole long after the kings, between these years.
LATE, LATER = 0.06, (1700, 1890)
WHITE, BRICK = "pagan_white", "pagan"


def monument(feature: Feature) -> bool:
    """Whether the map itself says that a building is a monument."""
    tags = feature.tags
    return "building" in tags and bool(tags.get("historic") or tags.get("ruins") or tags.get("amenity") == "place_of_worship" or tags["building"] in ("ruins", "temple"))


def untagged(feature: Feature) -> bool:
    return feature.tags.get("building") == "yes" and not set(feature.tags) - {"building", "source", "note"}


def found(features: list[Feature], houses: list[shapely.Point], geography: dict) -> list[Feature]:
    """Every feature that counts as a monument. `houses` are the middles of outlines that programs saw in pictures, which are houses."""
    areas = [f for f in features if f.shape.geom_type.endswith("Polygon")]
    certain, open_ = [f for f in areas if monument(f)], [f for f in areas if untagged(f)]
    zone = place.area(geography["monuments"]["zone"])
    middles = [place.plane(f.shape).centroid for f in open_]
    lived, others = shapely.STRtree(houses), shapely.STRtree(middles)
    for f, at in zip(open_, middles, strict=True):
        around = at.buffer(NEAR)
        if zone.contains(at) and len(lived.query(around, predicate="intersects")) < HOUSES and len(others.query(around, predicate="intersects")) < CROWD:
            certain.append(f)
    return certain


def built(at: shapely.Point, geography: dict, rng: np.random.Generator) -> int:
    """A year for a monument without one, by the part of the plain it stands in."""
    if rng.random() < LATE:
        return int(rng.integers(*LATER))
    rules = geography["monuments"]
    span = next((a["built"] for a in rules["ages"] if place.area(a["area"]).contains(at)), rules["elsewhere"])
    return int(rng.triangular(*span))


def lesser(chosen: list[Feature], dots: list[tuple[str, float, float]], land: BaseGeometry, closed: BaseGeometry, geography: dict) -> tuple[list[Building], list[shapely.Polygon]]:
    """The buildings of every monument, and the ground each stands on: those with an outline, and the `dots`, of which only the place is known.

    Those on the `land` of a landmark are left out, and the lost ones keep off `closed` too.
    """
    out: list[Building] = []
    grounds: list[shapely.Polygon] = []
    shapely.prepare(land)
    seen = set()
    for f in chosen:
        if f.id in seen:
            continue
        seen.add(f.id)
        shape = max(place.polygons(place.plane(f.shape)), key=lambda p: p.area)
        outline = clean(shapely.Polygon(shape.exterior), 0.4)
        if outline is None or not SCRAP <= outline.area <= COMPOUND or land.intersects(outline) or max(map(abs, outline.centroid.coords[0])) > place.HALF * 0.98:
            continue
        rng = dice(f.id)
        year = re.match(r"\d{3,4}", f.tags.get("date_start", f.tags.get("start_date", "")))
        out += _made(outline, int(year.group()) if year else built(outline.centroid, geography, rng), rng)
        grounds.append(outline)
    known, zone = shapely.STRtree(grounds), place.area(geography["monuments"]["zone"])
    for name, x, y in dots:
        rng = dice(name)
        side = float(np.clip(rng.lognormal(1.8, 0.3), 3.5, 11))
        square = place.rectangle(x, y, side, side, rng.normal(5, 6))
        # One beside an outline is that outline's, drawn a little off.
        if not zone.contains(square) or land.intersects(square) or len(known.query(square.buffer(3), predicate="intersects")):
            continue
        square = shapely.geometry.polygon.orient(square)
        out += _made(square, built(square.centroid, geography, rng), rng)
        grounds.append(square)
    out += _lost(grounds, shapely.union_all([land, closed]), geography, np.random.default_rng(1287))
    return out, grounds


def _lost(grounds: list[shapely.Polygon], closed: BaseGeometry, geography: dict, rng: np.random.Generator) -> list[Building]:
    """Small monuments beside the known ones, which stood until some year between the end of the kings and the 19th century."""
    shapely.prepare(closed)
    zone = place.area(geography["monuments"]["zone"])
    shapely.prepare(zone)
    out: list[Building] = []
    # The known ones and the lost ones laid out so far, by squares of 40 metres, so that no two stand in each other.
    near: dict[tuple[int, int], list[tuple[float, float, float]]] = {}

    def cell(x: float, y: float) -> tuple[int, int]:
        return int(x // 40), int(y // 40)

    for g in grounds:
        x, y = g.centroid.coords[0]
        near.setdefault(cell(x, y), []).append((x, y, (g.area / 2) ** 0.5 + 1))
    count = 0
    for _ in range(geography["monuments"]["lost"] * 12):
        if count == geography["monuments"]["lost"]:
            break
        x, y = grounds[int(rng.integers(len(grounds)))].centroid.coords[0]
        away, turn = rng.uniform(12, 130), rng.uniform(0, 2 * np.pi)
        x, y = x + away * np.cos(turn), y + away * np.sin(turn)
        side = float(np.clip(rng.lognormal(1.65, 0.35), 3, 12))
        i, j = cell(x, y)
        if any(np.hypot(x - a, y - b) < side * 0.75 + r for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, b, r in near.get((i + di, j + dj), [])):
            continue
        box = shapely.geometry.polygon.orient(place.rectangle(x, y, side, side * rng.uniform(1, 1.25), rng.normal(5, 6)))
        if not zone.contains(box) or closed.intersects(box):
            continue
        near.setdefault((i, j), []).append((x, y, side * 0.75))
        start = int(rng.triangular(*next((a["built"] for a in geography["monuments"]["ages"] if place.area(a["area"]).contains(box.centroid)), geography["monuments"]["elsewhere"])))
        end = int(rng.triangular(1310, 1500, 1890))
        out += [b for b in _made(box, start, rng, until=end) if b.start < b.end]
        count += 1
    return out


def _made(shape: shapely.Polygon, start: int, rng: np.random.Generator, until: int = place.NOW) -> list[Building]:
    box = shapely.geometry.polygon.orient(shapely.Polygon(box_around(shape)))
    ring = np.array(box.exterior.coords)
    sides = sorted([float(np.hypot(*(ring[1] - ring[0]))), float(np.hypot(*(ring[2] - ring[1])))])
    fill, long, throw = shape.area / box.area, sides[1] / sides[0], rng.random()
    bare = max(start + 40, int(rng.triangular(*BARE)))
    seed = int(rng.integers(1, 32000))
    tops = _tops(start, until, rng)
    if long > 1.55 and shape.area > 70:
        return _monastery(shape, sides[0], start, until, bare, seed, rng)
    round_ = 0.7 < fill < 0.86 and long < 1.18
    if round_ or throw < 0.4 or shape.area < 16:
        return _pagoda(shape, box, sides[0], round_, start, until, bare, tops, seed, rng)
    return _temple(shape, box, sides[0], start, until, bare, tops, seed, rng)


def _tops(start: int, until: int, rng: np.random.Generator) -> list[tuple[int, int, float]]:
    """The spans of years of a monument's point: from, until, and how much of it stands."""
    spans, at, left = [], start, 1.0
    if start < TOPPLED[0] and rng.random() < FALLEN:
        fell = int(rng.triangular(*TOPPLED))
        spans.append((at, fell, 1.0))
        at, left = fell, float(rng.uniform(0.0, 0.45))
        if rng.random() < AGAIN:
            again = int(rng.triangular(*REBUILT))
            spans.append((at, again, left))
            at, left = again, 1.0
    if left == 1.0 and rng.random() < SHAKEN:
        spans.append((at, QUAKE, 1.0))
        mended = int(rng.integers(*MENDED))
        spans.append((QUAKE, mended, float(rng.uniform(0.1, 0.5))))
        at = mended
    spans.append((at, until, left))
    return [(a, min(b, until), part) for a, b, part in spans if a < until]


def _skins(start: int, end: int, bare: int) -> list[tuple[int, int, str]]:
    """White until its stucco fell off, bare brick after it."""
    if end <= bare:
        return [(start, end, WHITE)]
    return [(start, end, BRICK)] if start >= bare else [(start, bare, WHITE), (bare, end, BRICK)]


def _step(shape: shapely.Polygon, high: float, start: int, end: int, bare: int, seed: int) -> list[Building]:
    return [Building(shape, skin, round(high, 1), a, b, FLAT, seed=seed, paved=False) for a, b, skin in _skins(start, end, bare)]


def _point(shape: shapely.Polygon, foot: float, rise: float, tops: list[tuple[int, int, float]], bare: int, seed: int) -> list[Building]:
    """What stands on the terraces: a wall up to `foot` and a steep point on it, or a stump of it while it is broken."""
    half = 2 * shape.area / shape.length * 0.94
    out = []
    for start, end, part in tops:
        for a, b, skin in _skins(start, end, bare):
            if part == 1.0:
                out.append(Building(shape, skin, round(foot, 1), a, b, HIP, round(rise, 1), half, seed=seed, paved=False))
            elif part > 0.05:
                # A broken point is a lower and flatter heap of brick on the same foot.
                out.append(Building(shape, BRICK, round(foot * (0.8 + 0.2 * part), 1), a, b, HIP, round(rise * part, 1), half * 0.6, seed=seed, paved=False))
    return out


def _temple(shape: shapely.Polygon, box: shapely.Polygon, side: float, start: int, until: int, bare: int, tops: list, seed: int, rng: np.random.Generator) -> list[Building]:
    body = float(np.clip(side * rng.uniform(0.45, 0.6), 2.4, 11))
    step = float(np.clip(side * 0.07, 0.4, 1.4))
    out = _step(shape, body, start, until, bare, seed)
    x, y = box.centroid.coords[0]
    # The middle of the body bears the terraces, whatever porches the outline has.
    core = shapely.affinity.scale(box, 0.8, 0.8)
    if not shape.buffer(0.3).contains(core):
        core = shapely.affinity.scale(box, 0.62, 0.62)
    out += _step(core, body + step, start, until, bare, seed)
    if side > 6:
        out += _step(shapely.affinity.scale(core, 0.78, 0.78), body + 2 * step, start, until, bare, seed)
    turn = np.array(box.exterior.coords)
    along = turn[1] - turn[0]
    tower = side * rng.uniform(0.36, 0.44)
    foot = shapely.geometry.polygon.orient(place.rectangle(x, y, tower, tower, float(np.degrees(np.arctan2(along[0], along[1])))))
    return out + _point(foot, body + (2 if side > 6 else 1) * step + tower * 0.55, tower * rng.uniform(1.3, 1.8), tops, bare, seed)


def _pagoda(shape: shapely.Polygon, box: shapely.Polygon, side: float, round_: bool, start: int, until: int, bare: int, tops: list, seed: int, rng: np.random.Generator) -> list[Building]:
    x, y = box.centroid.coords[0]
    step = float(np.clip(side * 0.13, 0.4, 2.4))
    out: list[Building] = []
    level = 0.0
    if not round_:
        shares = (1.0, 0.82, 0.66) if side > 7 else (1.0, 0.78)
        for share in shares:
            level += step
            out += _step(shape if share == 1.0 else shapely.affinity.scale(box, share, share), level, start, until, bare, seed)
    r = side * (0.46 if round_ else 0.27 if side > 7 else 0.33)
    if round_:
        # A bell as wide as the whole pagoda: a drum, and the shoulders on it.
        level += r * 0.8
        out += _step(shapely.geometry.polygon.orient(shapely.Point(x, y).buffer(r, quad_segs=3)), level, start, until, bare, seed)
        r *= 0.8
    drum = shapely.geometry.polygon.orient(shapely.Point(x, y).buffer(r, quad_segs=3))
    return out + _point(drum, level + r * rng.uniform(0.8, 1.1), r * rng.uniform(1.6, 2.2), tops, bare, seed)


def _monastery(shape: shapely.Polygon, side: float, start: int, until: int, bare: int, seed: int, rng: np.random.Generator) -> list[Building]:
    """Thick walls with a flat roof, a lower second floor, and in a later age open walls without them."""
    body = float(np.clip(side * 0.45, 3.5, 7.5))
    fallen = int(rng.integers(1400, 1800)) if rng.random() < 0.7 else until
    fallen = min(max(fallen, start + 60), until)
    out = _step(shape, body, start, fallen, bare, seed)
    upper = shapely.affinity.scale(shape, 0.6, 0.6)
    out += _step(upper, body + 3.2, start, fallen, bare, seed)
    if fallen < until:
        inner = shape.buffer(-1.3, join_style="mitre")
        walls = shape.difference(inner) if inner.geom_type == "Polygon" and not inner.is_empty else shape
        ring = shapely.geometry.polygon.orient(walls) if walls.geom_type == "Polygon" else shape
        out.append(Building(ring, BRICK, round(body * float(rng.uniform(0.35, 0.8)), 1), fallen, until, FLAT, seed=seed, paved=False))
    return out


def enclosures(features: list[Feature], grounds: list[shapely.Polygon], geography: dict) -> list[dict]:
    """The low walls of brick around the yards of temples, which OpenStreetMap maps as lines, as walls of the geography."""
    if not grounds:
        return []
    tree = shapely.STRtree(grounds)
    zone = place.area(geography["monuments"]["zone"])
    out = []
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("barrier") != "wall" or "historic" in f.tags:
            continue
        line = place.plane(f.shape).simplify(0.6)
        if not 12 < line.length < 700 or not zone.contains(line.centroid):
            continue
        # Its yard holds a monument, or one stands close beside a wall that is broken.
        yard = shapely.convex_hull(line)
        if not len(tree.query(yard, predicate="contains")) and not len(tree.query(yard.buffer(6), predicate="intersects")):
            continue
        lon, lat = place.to_globe(*np.array(line.coords).T)
        out.append({"name": f"Yard wall {f.id}", "from": int(dice(f.id).integers(1100, 1290)), "to": "now", "width": 0.9, "height": 1.7, "surface": "brick",
                    "points": np.column_stack([lat, lon]).tolist()})
    return out
