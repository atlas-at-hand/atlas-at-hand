"""The houses of Hong Kong before today's.

OpenHistoricalMap has some 5,000 of them as volunteers traced them from old plans, most of Victoria about 1897, Shau Kei Wan,
the peninsula, and every block of the Walled City (`traced`). The others are estimates, laid out by rule (city/quarters.py).
Most people lived in tong lau: rows of narrow houses with a shop below and floors let bed by bed above, two storeys high at
first, three from about 1870, four between the wars and up to eight after 1955. Shanghai's rule for terraces makes the rows
(shanghai/fabric.py). The huts of squatters, the blocks that the government built for them, and the boats on which thousands
lived in the typhoon shelters have rules of their own.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing import fabric as beijing
from atlas.derivations.beijing.fabric import lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import box_around, halves
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.today import dice
from atlas.derivations.shanghai import fabric as shanghai
from atlas.importers import ohm_hong_kong as ohm
from atlas.importers.osm import Feature

# Lots of the styles in square metres, where the entry has none.
LOTS = {"hong": 1100, "works": 2600, "shanty": 42, "garden": 1100}
# A block of tong lau larger than this is cut into builders' lots of about ESTATE square metres.
BLOCK, ESTATE, SMALLEST = 5_200.0, 3_000.0, 260.0
# How many years a row stood before another took its place.
ROW_LASTS = (32, 95)
# The storeys of a row by the year it was built, fewest and most, and the height of a storey in metres.
STOREYS = ((1841, 2, 2, 3.7), (1870, 2, 3, 3.8), (1903, 3, 4, 3.8), (1935, 3, 5, 3.6), (1955, 6, 8, 3.1), (1967, 8, 16, 3.0))
# Resettlement blocks: seven storeys, each slab 12 by 60 m or a little shorter, so far apart.
SLAB, APART, SEVEN = (12.0, 58.0), 17.0, 20.5
# The Walled City's houses of the 1950s made way for blocks of 10 to 14 storeys, one by one, in these years.
WALLED, REBUILT = (22.33215, 114.19027), (1964, 1979)
# Boats are about so long and wide, and lie in rows so far apart, in metres.
BOAT, MOORED = ((7.0, 11.0), (2.4, 3.2)), (5.0, 19.0)
FARMS = 150
# The front and the depth of a house in a walled village.
ROW_HOUSE = (3.2, 5.6)


def storeys(year: int, rng: np.random.Generator) -> float:
    """The height of a tong lau built in a year."""
    _, low, high, each = next((row for row in reversed(STOREYS) if year >= row[0]), STOREYS[0])
    return int(rng.integers(low, high + 1)) * each + rng.uniform(0.2, 0.8)


def tong_lau(shape: shapely.Polygon, start: int, end: int, height: float, seed: int, throw: float) -> Building:
    """Under tiles until about 1900, and under a flat roof later. Before the British the towns had houses of one storey."""
    if start < STOREYS[0][0]:
        return roofed(Building(shape, "siheyuan", 3.8 + throw, start, end, seed=seed), 0.5)
    if start < 1903:
        return roofed(Building(shape, "shikumen", height, start, end, seed=seed), 0.5)
    if start < 1946:
        return Building(shape, "plastered" if throw < 0.6 else "portland", height, start, end, seed=seed)
    return Building(shape, "dusty" if throw < 0.6 else "flats", height, start, end, seed=seed)


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, part: int = 0, parts: int = 1, seed: int = 1841) -> list[Building]:
    """The quarters laid out by rule, or every one in `parts` of them. Each has its own chance, so that several processes make the same city as one."""
    entries = geography["towns"]
    order = shanghai.ranks(entries)
    # Huts stood where a block or a park was built later, so the towns, the huts and the blocks each share out their own ground.
    groups: dict[str, list[dict]] = {}
    for entry in entries:
        groups.setdefault(entry["style"] if entry["style"] in ("shanty", "block") else "town", []).append(entry)
    found = {q.name: q for group in groups.values() for q in quarters(group)}
    out: list[Building] = []
    for at, entry in enumerate(entries):
        if at % parts != part:
            continue
        rng = np.random.default_rng([seed, at])
        style, quarter = entry["style"], found[entry["name"]]
        if style == "shanty":
            ground = closed
        else:
            ground = shapely.union_all([closed, lanes(features, quarter.area, shanghai.STREETS, half=3.6 if style == "tong" else 5.0)])
        if style == "tong":
            made = tong(quarter, ground, order, rng, geography["gardens"])
        elif style == "block":
            made = blocks(quarter, ground, rng)
        else:
            quarter.lot = entry.get("lot", LOTS.get(style, 260))

            def build(q: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, style: str = style) -> Building:
                if style == "village":
                    return village(shape, start, end, rng)
                return shanghai.house(style, shape, start, end, rng)

            made = laid_out([quarter], ground, geography["gardens"], build, turns=(), rng=rng, lot=max(quarter.lot, 100), block=max(500.0, quarter.lot * 2.5),
                            lasts=(60, 130) if style != "shanty" else (12, 26), ranks=order, gap=2.0 if style == "shanty" else None, shortest=3 if style == "shanty" else 12)
        if style == "garden":
            made = [villa for b in made if (villa := _in_garden(b, rng)) is not None]
        out += made
        for year in entry.get("ruins", []):
            out += shanghai.burned(made, year, rng) if style != "shanty" else []
    return out


def village(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of grey brick under tiles, in a row with its neighbours."""
    return roofed(Building(shape, "siheyuan", rng.uniform(3.6, 5.2), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.5)


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1420) -> list[Building]:
    """The villages, by Beijing's rule for their shapes, and a walled one in rows."""
    rng = np.random.default_rng(seed)
    loose = geography | {"villages": [v for v in geography["villages"] if "rows" not in v]}
    out = [village(b.shape, b.start, b.end, rng) for b in beijing.villages(loose, closed, features, seed)]
    for entry in geography["villages"]:
        if "rows" in entry:
            out += _in_rows(entry, rng)
    return out


def _in_rows(entry: dict, rng: np.random.Generator) -> list[Building]:
    """The houses inside the walls of a village, in rows on both sides of the lane from its gate. `rows` has its corners, the first two at the gate's side."""
    corners = np.array([place.spot(at) for at in entry["rows"]])
    across, deep = corners[1] - corners[0], corners[3] - corners[0]
    wide, long = float(np.hypot(*across)), float(np.hypot(*deep))
    (wx, wy), (dx, dy) = across / wide, deep / long
    frame = shapely.affinity.affine_transform
    years, shares = zip(*entry["levels"], strict=True)
    quarter = Quarter(entry["name"], place.area(entry["rows"]), np.array(years), np.array(shares, float), 40)
    (front, depth), (lane, alley) = ROW_HOUSE, (3.0, 1.8)
    out = []
    for row in range(int(long // (depth + alley))):
        for side in (0, 1):
            for i in range(int((wide - lane) / 2 // front)):
                x, y = side * (wide + lane) / 2 + i * front, row * (depth + alley) + alley / 2
                house = frame(shapely.box(x, y, x + front, y + depth), (wx, dx, wy, dy, *corners[0]))
                out += [village(shapely.geometry.polygon.orient(house), start, end, rng) for start, end in quarter.spans(rng.random(), rng) if end - start >= 3]
    return out


def _in_garden(building: Building, rng: np.random.Generator) -> Building | None:
    """A villa in the middle of its lot, which quarters lay out in full."""
    middle, box = building.shape.representative_point(), box_around(building.shape)
    along = box[1] - box[0]
    shape = place.rectangle(middle.x, middle.y, rng.uniform(12, 17), rng.uniform(15, 24), float(np.degrees(np.arctan2(along[0], along[1]))))
    inside = shape.intersection(building.shape)
    if inside.geom_type != "Polygon" or inside.area < 110:
        return None
    building.shape, building.height = shapely.geometry.polygon.orient(inside), rng.uniform(7.5, 11)
    return roofed(building, 0.55)


def tong(quarter: Quarter, closed: BaseGeometry, order, rng: np.random.Generator, gardens: list[dict]) -> list[Building]:
    """Rows of tong lau, lot by lot of their builders."""
    blocks_: list[shapely.Polygon] = []
    for piece in place.polygons(quarter.area.difference(closed)):
        blocks_ += [p for p in (halves(piece, ESTATE, 3.0, rng) if piece.area > BLOCK else [piece]) if p.area > SMALLEST]
    parks = [(place.year(g["from"]), place.year(g["to"]), place.area(g["area"])) for g in gardens]
    out: list[Building] = []
    for block, rank in zip(blocks_, order(quarter, blocks_, rng).tolist(), strict=True):
        shapes = list(shanghai.rows(block, rng))
        for start, end in quarter.spans(rank, rng):
            for made, gone, park in parks:
                if park.intersection(block).area > 0.4 * block.area:
                    start, end = (gone, end) if start >= made else (start, min(end, made))
            for shape in shapes:
                # Each owner of a few houses rebuilt when he chose.
                at = start
                while end - at >= 6:
                    until = at + int(rng.integers(*ROW_LASTS))
                    until = until if end - until > 15 else end
                    out.append(tong_lau(shape, at, until, storeys(at, rng), int(rng.integers(1, 32000)), rng.random()))
                    at = until
    return out


def blocks(quarter: Quarter, closed: BaseGeometry, rng: np.random.Generator) -> list[Building]:
    """Resettlement blocks in rows, two slabs joined by a short wing in the middle, as an H."""
    out = []
    for piece in place.polygons(quarter.area.difference(closed)):
        if piece.area < 2500:
            continue
        box = box_around(piece)
        along = max((box[1] - box[0], box[2] - box[1]), key=lambda v: float(np.hypot(*v)))
        turn = float(np.degrees(np.arctan2(along[0], along[1])))
        u = along / np.hypot(*along)
        v, middle, reach = np.array([-u[1], u[0]]), np.array(piece.centroid.coords[0]), float(np.hypot(*along)) * 1.2
        (wide, long), start, end = SLAB, None, 0
        for i, a in enumerate(np.arange(-reach, reach, wide + APART)):
            for b in np.arange(-reach, reach, long + 14):
                x, y = middle + v * a + u * b
                slab = place.rectangle(x, y, wide, long, turn)
                if piece.contains(slab):
                    if start is None or i % 2 == 0:
                        start, end = next(iter(quarter.spans(0.35 + 0.4 * rng.random(), rng)), (0, 0))
                    if end - start < 4:
                        continue
                    out.append(Building(shapely.geometry.polygon.orient(slab), "panel", SEVEN, start, end, seed=int(rng.integers(1, 32000))))
    return out


def traced(features: list[Feature], taken: set[str]) -> list[Building]:
    """The houses of OpenHistoricalMap that have a year. Where nobody knows the end of one, it takes one from when houses of its age made way."""
    out = []
    walled = shapely.Point(place.spot(WALLED)).buffer(150)
    for f in features:
        first, last = ohm.years(f)
        if "building" not in f.tags or f.id in taken or first is None or not f.shape.geom_type.endswith("Polygon"):
            continue
        rng = dice(f.id)
        for piece in place.polygons(place.plane(f.shape)):
            shape = clean(piece, 0.5)
            if shape is None or shape.area < 22 or max(map(abs, shape.bounds)) > place.HALF * 0.985:
                continue
            seed, throw = int(rng.integers(1, 32000)), rng.random()
            if walled.contains(shape.centroid) and first >= 1945:
                out += _walled(shape, first, last, rng, seed)
                continue
            end = last or _gone(first, rng)
            if end - first < 4:
                continue
            if first < STOREYS[0][0]:
                out.append(village(shape, first, end, rng))
            elif f.tags["building"] in ("warehouse", "industrial") or (shape.area > 700 and first < 1946):
                out.append(roofed(Building(shape, "victorian" if first < 1905 else "redbrick", rng.uniform(8, 13), first, end, seed=seed), 0.35))
            elif first >= 1950 and shape.area > 500:
                out.append(Building(shape, "panel" if f.tags["building"] in ("residential", "apartments", "yes") else "dusty", _tall(f, first, rng), first, end, seed=seed))
            else:
                out.append(tong_lau(shape, first, end, storeys(first, rng), seed, throw))
    return out


def _gone(first: int, rng: np.random.Generator) -> int:
    if first < 1903:
        return int(rng.integers(1906, 1938)) if rng.random() < 0.4 else int(rng.integers(1950, 1982))
    return int(rng.integers(1955, 1992)) if first < 1946 else int(rng.integers(1978, 2012))


def _tall(feature: Feature, first: int, rng: np.random.Generator) -> float:
    levels = feature.tags.get("building:levels", "")
    if levels.isdigit():
        return int(levels) * 2.95 + 0.6
    return SEVEN if first < 1965 else rng.uniform(24, 48)


def _walled(shape: shapely.Polygon, first: int, last: int | None, rng: np.random.Generator, seed: int) -> list[Building]:
    """A house of the Walled City: two to four floors in the 1950s, and a block of up to fourteen in its place later. It came down in 1993 or early in 1994."""
    end = 1993 if rng.random() < 0.35 else 1994
    end = min(end, last) if last else end
    kind = "dusty" if rng.random() < 0.65 else "flats"
    tall = int(rng.integers(10, 15)) * 2.75 + 0.5 if shape.area > 45 else int(rng.integers(6, 11)) * 2.75 + 0.5
    if first < 1960:
        turn = min(int(rng.integers(*REBUILT)), end)
        low = Building(shape, kind, int(rng.integers(2, 5)) * 3.0, first + int(rng.integers(0, 5)), turn, seed=seed)
        return [low, Building(shape, kind, tall, turn, end, seed=seed)] if end - turn > 3 else [low]
    first += int(rng.integers(0, 9)) if end > 1980 else 0
    return [Building(shape, kind, tall if end > 1980 else int(rng.integers(3, 7)) * 3.0, first, end, seed=seed)]


def boats(geography: dict, sea: BaseGeometry, seed: int = 1919) -> list[Building]:
    """Boats on which people lived, moored side by side with lanes of water between their rows."""
    rng = np.random.default_rng(seed)
    out = []
    for entry in geography["boats"]:
        area = place.area(entry["area"]).difference(shapely.union_all([sea.boundary.buffer(12)]))
        box = box_around(place.area(entry["area"]))
        along = max((box[1] - box[0], box[2] - box[1]), key=lambda v: float(np.hypot(*v)))
        u = along / np.hypot(*along)
        v, middle, reach = np.array([-u[1], u[0]]), np.array(area.centroid.coords[0]), float(np.hypot(*along))
        quarter = Quarter(entry["name"], area, np.array([place.year(y) for y, _ in entry["levels"]]), np.array([s for _, s in entry["levels"]], float), 40)
        for a in np.arange(-reach, reach, MOORED[1]):
            row = rng.random()
            for b in np.arange(-reach, reach, MOORED[0]):
                x, y = middle + v * (a + rng.normal(0, 1.2)) + u * (b + rng.normal(0, 0.7))
                at = shapely.Point(x, y)
                # A row fills along its length, with a few gaps.
                rank = 0.75 * row + 0.25 * rng.random()
                turn = float(np.degrees(np.arctan2(v[0], v[1]))) + rng.normal(0, 5)
                hull = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(*BOAT[1]), rng.uniform(*BOAT[0]), turn))
                if not area.contains(at) or not sea.contains(hull):
                    continue
                for start, end in quarter.spans(rank, rng):
                    if end - start >= 4:
                        out.append(roofed(Building(hull, "hut", rng.uniform(1.3, 2.0), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.35))
    return out


def dry(houses: list[Building], shore: Shores) -> list[Building]:
    """A house on land won from the sea begins once the land is there."""
    pieces = [(made, part) for made, shape in shore.fills for part in place.polygons(shape)]
    tree = shapely.STRtree([part for _, part in pieces])
    wet = shapely.STRtree([part.buffer(-1.5) for part in place.polygons(shore.today)])
    drowned = set(wet.query([b.shape for b in houses], predicate="intersects")[0].tolist())
    out = []
    for i, house in enumerate(houses):
        if i in drowned:
            continue
        won = [pieces[j][0] for j in tree.query(house.shape, predicate="intersects").tolist() if pieces[j][1].intersection(house.shape).area > 2]
        if won:
            house.start = max(house.start, max(won) + 1)
        if house.end - house.start >= 3:
            out.append(house)
    return out


def country(sea: BaseGeometry, near: BaseGeometry, low, seed: int = 1669) -> Iterator[Building]:
    """Single farms and small hamlets in the valleys. `low` says whether a place is level ground."""
    rng = np.random.default_rng(seed)
    town, water = near.buffer(150), sea.buffer(60)
    shapely.prepare(town)
    shapely.prepare(water)
    for x, y in rng.uniform(-place.HALF * 0.95, place.HALF * 0.95, (FARMS * 9, 2)):
        at = shapely.Point(x, y)
        if town.contains(at) or water.contains(at) or not low(x, y):
            continue
        start, end, turn = int(rng.integers(1690, 1880)), int(rng.integers(1950, 1995)), rng.uniform(0, 180)
        for k in range(int(rng.integers(2, 7))):
            side = np.radians(turn + 90)
            shape = place.rectangle(x + np.sin(side) * k * 7.5, y + np.cos(side) * k * 7.5, 7, 11, turn)
            yield village(shapely.geometry.polygon.orient(shape), start + int(rng.integers(0, 60)), end, rng)
