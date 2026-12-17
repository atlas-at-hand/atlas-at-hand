"""The houses of Kyoto before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Heian-kyō's blocks hold either the mansion of a court family, its halls joined by corridors behind an earthen wall, or
the houses of commoners along the streets with gardens and fields behind them. The medieval towns keep to the fronts of
the old blocks too. After Hideyoshi rebuilt the city the lots lie between today's lanes, most of which are his, and a
house of the town is a machiya: narrow on the street and deep behind it, under grey tiles.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.ops import substring

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import box_around, courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.kyoto import grid
from atlas.importers.osm import Feature

# The Ōnin war, Hideyoshi's new city, and Meiji: houses changed with each.
TURNS = (1467, 1590, 1868)
# A house of wood lasted a few generations before fire or age took it. Longer spans here keep the files small.
LASTS = (150, 350)
# How deep the houses along a street of the old plan reach into the block, in metres, then and in the Middle Ages.
DEEP, MEDIEVAL_DEEP = 17, 14
# A street of the old plan is drawn while a block beside it is built on at least this much, and no longer than this.
STREETS, STREETS_UNTIL, LAID_OUT = 0.12, 1590, 850
LANES = {"residential", "living_street", "pedestrian", "unclassified", "tertiary", "footway", "path", "service"}
PATHS = {"footway", "path", "service", "pedestrian"}
# Today's avenues that were cleared of houses against fire in 1945, and the year the other wide streets were.
FIREBREAKS = ("五条通", "御池通", "堀川通")
WIDENED = 1912
# How far into a fire's area, in metres, the chance that a house burned grows from a half to three in four.
EDGE = 40 / np.log(3)
# How far into a block of the old plan its yards begin, in metres.
YARD = 24.0
# Half of the houses stand this many metres inside the edge of the towns, more further in.
FRAYED = 30.0
# Half the width of a medieval street beyond the old plan.
STREET_HALF = 3.0
WIDE = {"secondary", "primary", "trunk"}
FARMS = (((700, 1200, 1700, 1990), 260, (9, 14)),)
ROADS = {"trunk", "primary", "secondary", "tertiary"}
STREAMS = {"river", "canal", "stream"}
NEAR = 500


def _levels(entry: dict) -> tuple[np.ndarray, np.ndarray]:
    return np.array([place.year(y) for y, _ in entry["levels"]]), np.array([share for _, share in entry["levels"]], float)


def heian(geography: dict, closed: BaseGeometry, seed: int = 794) -> list[Building]:
    """The wards of Heian-kyō: mansions on whole blocks, and the houses of commoners along the streets."""
    rng = np.random.default_rng(seed)
    out: list[Building] = []
    found, seen = [], set()
    for entry in geography["heian"]:
        years, shares = _levels(entry)
        quarter = Quarter(entry["name"], shapely.Polygon(), years, shares, entry.get("lot", 140))
        parts = []
        for spec in entry["blocks"]:
            sides = ["east", "west"] if spec["side"] == "both" else [spec["side"]]
            if entry.get("style") == "palace":
                parts.append(grid.area(spec))
                continue
            for side in sides:
                for key, block in grid.blocks(side, spec["rows"], spec["columns"]):
                    if key in seen:
                        continue
                    seen.add(key)
                    if entry.get("style") == "precinct":
                        continue
                    if rng.random() < entry.get("mansions", 0):
                        out += estate(quarter, block, rng)
                    else:
                        parts.append(block.difference(block.buffer(-DEEP, join_style="mitre")))
        quarter.area = shapely.union_all(parts)
        found.append(quarter)
    for shape, start, end in precincts(geography):
        out += walled(shape, start, end, rng)
    styles = {entry["name"]: entry.get("style", "itaya") for entry in geography["heian"]}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    return out + laid_out(found, closed, geography["gardens"], build, turns=TURNS[:1], rng=rng, lot=140, block=900, lasts=LASTS)


def precincts(geography: dict) -> list[tuple[shapely.Polygon, int, int]]:
    """The ground of the temples and the garden on the old plan, with their years."""
    out = []
    for entry in geography["heian"]:
        if entry.get("style") != "precinct":
            continue
        blocks = [shape for spec in entry["blocks"] for _, shape in grid.blocks(spec["side"], spec["rows"], spec["columns"])]
        years, _ = _levels(entry)
        out.append((shapely.union_all(blocks).envelope, int(years[0]), place.NOW if years[-1] >= 2000 else int(years[-1])))
    return out


def yards(geography: dict, features: list[Feature]) -> list[BaseGeometry]:
    """The middles of the blocks of the old plan, and of the medieval towns beyond it, behind the houses on their fronts:
    gardens and fields, not trodden ground. The palace's and the temples' blocks are left out."""
    plan = _plan()
    beyond = []
    for entry in geography["medieval"]:
        area = place.area(entry["area"]).difference(plan)
        if lines := _beyond(features, area):
            beyond.append(area.difference(shapely.union_all(lines).buffer(STREET_HALF + MEDIEVAL_DEEP + 8)))
    kept = set()
    for entry in geography["heian"]:
        if entry.get("style") in ("palace", "precinct"):
            continue
        for spec in entry["blocks"]:
            for side in (["east", "west"] if spec["side"] == "both" else [spec["side"]]):
                kept |= {key for key, _ in grid.blocks(side, spec["rows"], spec["columns"])}
    return beyond + [shape.buffer(-YARD, join_style="mitre") for side in ("east", "west")
                     for key, shape in grid.blocks(side, (0, grid.ROWS - 1), (0, grid.COLUMNS - 1)) if key in kept]


def walled(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """An earthen wall under tiles around a rectangle, with a gate in the middle of its south side."""
    x0, y0, x1, y1 = shape.bounds
    w, d, seed = x1 - x0, y1 - y0, int(rng.integers(1, 32000))
    sides = [((x0 + x1) / 2, y1 - 1, w, 1.8), (x0 + 1, (y0 + y1) / 2, 1.8, d), (x1 - 1, (y0 + y1) / 2, 1.8, d),
             (x0 + w * 0.24, y0 + 1, w * 0.46, 1.8), (x1 - w * 0.24, y0 + 1, w * 0.46, 1.8)]
    return [roofed(Building(place.rectangle(x, y, a, b, 0), "rammed", 3.2, start, end, seed=seed), 0.5) for x, y, a, b in sides]


def estate(quarter: Quarter, block: shapely.Polygon, rng: np.random.Generator) -> list[Building]:
    """A mansion of the court on its block: halls joined by corridors, and an earthen wall around them with a gate."""
    x0, y0, x1, y1 = block.bounds
    cx, cy, side = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0
    s = side / 120
    halls = [(0, 12, 26, 13, 7.5), (0, 38, 22, 11, 6.5), (-33, 14, 11, 19, 6), (33, 14, 11, 19, 6), (-33, -28, 9, 8, 5), (33, -28, 9, 8, 5)]
    corridors = [(-19, 14, 15, 3.4), (19, 14, 15, 3.4), (0, 28, 3.4, 9), (-33, -8, 3.4, 22), (33, -8, 3.4, 22)]
    walls = [(0, side / 2 - 1.2, side - 2, 1.6), (-side / 2 + 1.2, 0, 1.6, side - 2), (side / 2 - 1.2, 0, 1.6, side - 2),
             (-side * 0.27, -side / 2 + 1.2, side * 0.46 - 2, 1.6), (side * 0.27, -side / 2 + 1.2, side * 0.46 - 2, 1.6)]
    out = []
    for start, end in quarter.spans(rng.random(), rng):
        seed = int(rng.integers(1, 32000))
        for dx, dy, w, d, high in halls:
            if dx and rng.random() < 0.2:
                continue
            out.append(roofed(Building(place.rectangle(cx + dx * s, cy + dy * s, w * s, d * s, 0), "shinden", high * rng.uniform(0.85, 1.1), start, end, seed=seed), 0.55))
        for dx, dy, w, d in corridors:
            out.append(roofed(Building(place.rectangle(cx + dx * s, cy + dy * s, w * s, d * s, 0), "shinden", 3.2, start, end, seed=seed), 0.5))
        for dx, dy, w, d in walls:
            out.append(roofed(Building(place.rectangle(cx + dx, cy + dy, w, d, 0), "rammed", 2.6, start, end, seed=seed), 0.5))
    return out


def medieval(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1338) -> list[Building]:
    """The towns of the Middle Ages: houses on the front of the old blocks, and beyond the old plan on the front of
    today's streets, which there follow those of the time."""
    rng = np.random.default_rng(seed)
    every = [shape for side in ("east", "west") for _, shape in grid.blocks(side, (0, grid.ROWS - 1), (0, grid.COLUMNS - 1))]
    tree = shapely.STRtree(every)
    plan = _plan()
    found = quarters(geography["medieval"], lot=120)
    for quarter in found:
        near = [every[i] for i in tree.query(quarter.area, predicate="intersects")]
        beyond = quarter.area.difference(plan)
        lines = _beyond(features, beyond)
        band = shapely.union_all(lines).buffer(STREET_HALF + MEDIEVAL_DEEP).difference(shapely.union_all(lines).buffer(STREET_HALF)) if lines else shapely.Polygon()
        fronts = shapely.union_all([b.difference(b.buffer(-MEDIEVAL_DEEP, join_style="mitre")) for b in near]) if near else shapely.Polygon()
        quarter.area = shapely.union_all([quarter.area.intersection(plan).intersection(fronts), beyond.intersection(band)])
    styles = {entry["name"]: entry["style"] for entry in geography["medieval"]}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out(found, closed, geography["gardens"], build, turns=TURNS[:2], rng=rng, lot=120, block=900, lasts=LASTS)


def _plan() -> shapely.Polygon:
    """The ground of the old plan, out to the outer side of its edge streets."""
    every = [shape for side in ("east", "west") for _, shape in grid.blocks(side, (0, grid.ROWS - 1), (0, grid.COLUMNS - 1))]
    x0, y0, x1, _ = shapely.union_all(every).bounds
    return shapely.box(x0, y0, x1, grid.NORTH)


def _beyond(features: list[Feature], area: BaseGeometry) -> list[shapely.LineString]:
    """Today's streets and lanes within `area`."""
    if area.is_empty:
        return []
    shapely.prepare(area)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in (LANES | WIDE) - PATHS]
    return [part for line in lines if area.intersects(line) for part in shapely.get_parts(line.intersection(area)) if part.length > 20]


def streets(geography: dict, features: list[Feature]) -> list[dict]:
    """The streets of the old plan, each piece for the years in which a block beside it was lived in, and the streets of
    the medieval towns beyond it."""
    years = np.arange(min(place.year(e["levels"][0][0]) for e in geography["heian"]), STREETS_UNTIL)
    lived: dict[tuple, np.ndarray] = {}
    palace: set[tuple] = set()
    for entry in geography["heian"]:
        # The whole plan was laid out at once, and its streets stood open for a generation before the wards filled or emptied.
        on = (np.interp(years, *_levels(entry)) > STREETS) | (years < LAID_OUT)
        for spec in entry["blocks"]:
            for side in (["east", "west"] if spec["side"] == "both" else [spec["side"]]):
                for key, _ in grid.blocks(side, spec["rows"], spec["columns"]):
                    # A temple's walls stand on their own, and the streets beside them go with the blocks across them.
                    if entry.get("style") != "precinct":
                        lived.setdefault(key, on)
                    if entry.get("style") in ("palace", "precinct"):
                        palace.add(key)
    medieval = [(place.area(e["area"]), np.interp(years, *_levels(e), left=0, right=0) > STREETS) for e in geography["medieval"]]
    for side in ("east", "west"):
        for key, block in grid.blocks(side, (0, grid.ROWS - 1), (0, grid.COLUMNS - 1)):
            for area, on in medieval:
                if area.contains(block.centroid):
                    lived[key] = lived.get(key, np.zeros(len(years), bool)) | on
    groups: dict[tuple, list] = {}
    for street in grid.streets():
        if all(key in palace for key in street.beside):
            continue
        on = np.zeros(len(years), bool)
        for key in street.beside:
            on |= lived.get(key, False)
        edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
        for a, b in zip(edges[::2], edges[1::2], strict=True):
            groups.setdefault((int(years[a]), int(years[b - 1]) + 1, round(street.width, 1)), []).append(street.line)
    out = []
    for (start, end, width), lines in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(lines))):
            out.append({"from": start, "to": end, "width": width, "surface": "earth", "points": np.round(np.array(piece.coords), 1).tolist()})
    plan = _plan()
    for entry in geography["medieval"]:
        lines = _beyond(features, place.area(entry["area"]).difference(plan))
        if not lines:
            continue
        on = np.interp(years, *_levels(entry), left=0, right=0) > STREETS
        edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
        merged = shapely.get_parts(shapely.line_merge(shapely.union_all(lines)))
        for a, b in zip(edges[::2], edges[1::2], strict=True):
            for piece in merged:
                if piece.geom_type == "LineString":
                    out.append({"from": int(years[a]), "to": int(years[b - 1]) + 1, "width": STREET_HALF * 2, "surface": "earth",
                                "points": np.round(np.array(piece.coords), 1).tolist()})
    return out


def lanes(features: list[Feature], towns: BaseGeometry, kinds: set[str] = LANES, half: float = 2.4) -> BaseGeometry:
    """Today's lanes inside the towns, as ground without houses. Wide streets of today were narrow ones before."""
    shapely.prepare(towns)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in kinds
             and (f.tags["highway"] not in PATHS or "name" in f.tags)]
    return shapely.union_all([line.buffer(half, cap_style="flat", quad_segs=2) for line in lines if towns.intersects(line)])


def cleared_ways(features: list[Feature], rail: int) -> list[tuple[BaseGeometry, int]]:
    """Today's wide streets and railways, with the year their ground was cleared of houses."""
    breaks, wide, rails = [], [], []
    for f in features:
        if f.shape.geom_type != "LineString":
            continue
        kind = f.tags.get("highway")
        if f.tags.get("railway") == "rail" and not f.tags.get("tunnel") and "service" not in f.tags:
            rails.append(place.plane(f.shape).buffer(6, cap_style="flat"))
        elif kind in WIDE and not f.tags.get("tunnel"):
            line = place.plane(f.shape).buffer(7, cap_style="flat")
            (breaks if f.tags.get("name", "") in FIREBREAKS else wide).append(line)
    return [(shapely.union_all(rails), rail), (shapely.union_all(breaks), 1945), (shapely.union_all(wide), WIDENED)]


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, cuts: list[tuple[BaseGeometry, int]], name: str, seed: int = 1590) -> list[Building]:
    """The houses of the quarter `name` since Hideyoshi. They stand until today's buildings or streets take their ground.

    Each quarter is made on its own, so that they can be made side by side.
    """
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = [q for q in quarters(geography["towns"], lot=130) if q.name == name]
    seed += [entry["name"] for entry in geography["towns"]].index(name)
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]), LANES | WIDE)
    for shape, _ in cuts:
        shapely.prepare(shape)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if end >= quarter.years[-1] and quarter.shares[-1] > 0:
            # What stands at the end of the levels stays until a street or a building of today takes its place.
            end = min([year for ground, year in cuts if ground.intersects(shape)], default=place.NOW)
        return house(styles[quarter.name], shape, start, end, rng)

    rng = np.random.default_rng(seed)
    houses = laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=(), rng=rng, lot=130, block=2600, lasts=(200, 400))
    # The towns thin out towards their edges instead of ending on the drawn lines.
    edge = shapely.union_all([place.area(entry["area"]) for entry in geography["towns"]]).boundary
    inside = shapely.distance(shapely.centroid([b.shape for b in houses]), edge)
    kept = rng.random(len(houses)) < 1 / (1 + np.exp(-(inside - FRAYED) / (FRAYED * 0.8)))
    houses = [b for b, keep in zip(houses, kept.tolist(), strict=True) if keep]
    return burned(houses, geography["fires"], np.random.default_rng(seed + 1))


def burned(houses: list[Building], fires: list[dict], rng: np.random.Generator) -> list[Building]:
    """Houses in a great fire end in its year, and others stand on their lots one to five years later.

    The fires' areas are rough, so near their edge a house burns or not by chance, more often the further inside it is.
    """
    for fire in fires:
        area, year = place.area(fire["area"]), place.year(fire["year"])
        more = []
        middles = shapely.centroid([b.shape for b in houses])
        inside = shapely.distance(middles, area.exterior) * np.where(shapely.contains(area, middles), 1, -1)
        burn = rng.random(len(houses)) < 1 / (1 + np.exp(-inside / EDGE))
        for b, burns in zip(houses, burn.tolist(), strict=True):
            if burns and b.start < year < b.end:
                again = int(rng.integers(1, 6))
                if b.end - year > again + 3:
                    more.append(Building(b.shape, b.kind, b.height, year + again, b.end, b.roof, b.rise, b.inset, int(rng.integers(1, 32000)), b.paved))
                b.end = year
        houses = [b for b in houses if b.end - b.start >= 2] + more
    return houses


def settled(old: list[Building], today: list[Building], rng: np.random.Generator) -> list[Building]:
    """Old houses that would stand until today where no building of today stands end some time after the war."""
    tree = shapely.STRtree([b.shape for b in today])
    hit = np.zeros(len(old), bool)
    found, _ = tree.query([b.shape for b in old], predicate="intersects")
    hit[found] = True
    for b, under in zip(old, hit.tolist(), strict=True):
        if b.end == place.NOW and not under:
            b.end = max(b.start + 4, int(rng.integers(1950, 1995)))
    return old


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "palace":
        # The halls of the offices of state around their courts.
        return roofed(Building(courtyard(shape, 9) if throw < 0.6 else inner(shape, 0.55), "shinden", rng.uniform(6, 9), start, end, seed=seed), 0.5)
    if style == "kuge":
        return roofed(Building(courtyard(shape, 7) if throw < 0.7 else inner(shape, 0.5), "yashiki", rng.uniform(4, 5.5), start, end, seed=seed), 0.55)
    if style == "machiya":
        # One storey and a low loft before 1700, more often two storeys after.
        height = rng.uniform(4.2, 5.6) if start < 1700 or throw < 0.4 else rng.uniform(5.8, 7.2)
        return roofed(Building(shape, "machiya", height, start, end, seed=seed), 0.48)
    if style == "kayabuki":
        return roofed(Building(inner(shape, 0.3, long=1.7), "kayabuki", rng.uniform(3, 4), start, end, seed=seed, paved=False), 0.8)
    # A house of boards on the street, under a roof of boards held down with stones.
    return roofed(Building(inner(shape, 0.8), "itaya", rng.uniform(3.2, 4.4), start, end, seed=seed), 0.32)


def inner(shape: shapely.Polygon, share: float, long: float = 1.0) -> shapely.Polygon:
    """A rectangle turned as the lot, around its middle, with about this share of its area, and `long` times longer
    than the lot along its longer side, for its proportions."""
    box = box_around(shape)
    a, b = box[1] - box[0], box[3] - box[0]
    middle = box.mean(axis=0)
    stretch = long**0.5 if np.hypot(*a) >= np.hypot(*b) else long**-0.5
    sa, sb = share**0.5 * stretch, share**0.5 / stretch
    corners = [middle + (u * a * sa + v * b * sb) / 2 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    rect = shapely.geometry.polygon.orient(shapely.Polygon(corners))
    return rect if shape.contains(rect) else shape


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1420) -> list[Building]:
    """Villages at the places that keep their names, strung along the nearest road or stream, each of its own size and shape."""
    rng = np.random.default_rng(seed)
    lines = [f for f in features if f.shape.geom_type == "LineString" and (f.tags.get("highway") in ROADS or f.tags.get("waterway") in STREAMS)]
    ways, streams = [place.plane(f.shape) for f in lines], [f.tags.get("waterway") in STREAMS for f in lines]
    tree = shapely.STRtree(ways)
    entries = []
    for entry in geography["villages"]:
        at = shapely.Point(place.spot(entry["at"]))
        reach = entry["radius"] * float(np.exp(rng.normal(0, 0.35)))
        nearest = int(tree.nearest(at))
        ring = _village(at, reach, ways[nearest], streams[nearest], rng)
        years, shares = _levels(entry)
        entries.append(Quarter(entry["name"], ring, years, shares, 420))
    build: Callable[..., Building] = lambda _, shape, start, end, rng: house("kayabuki", shape, start, end, rng)
    return laid_out(entries, closed, [], build, turns=TURNS[2:], rng=rng, lot=420, block=2200, lasts=(150, 300))


def _village(at: shapely.Point, reach: float, way: shapely.LineString, stream: bool, rng: np.random.Generator) -> BaseGeometry:
    """Houses along a road or beside a stream, for two to five times `reach`, around a cluster where the name lies."""
    turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    core = reach * rng.uniform(0.35, 0.6) * rng.uniform(0.7, 1.2, 14)
    blob = np.column_stack([np.cos(turns) * core, np.sin(turns) * core])
    if way.distance(at) > NEAR:
        return shapely.Polygon(blob + (at.x, at.y)).buffer(30).buffer(-30)
    along, length = way.project(at), reach * rng.uniform(2, 5)
    street = substring(way, max(0.0, along - length * rng.uniform(0.3, 0.7)), min(way.length, along + length * rng.uniform(0.3, 0.7)))
    width = reach * rng.uniform(0.25, 0.45)
    if stream and street.length > 0:
        a, b = np.array(street.coords[0]), np.array(street.coords[-1])
        u, v = b - a, np.array([at.x, at.y]) - a
        side = 1.0 if u[0] * v[1] - u[1] * v[0] > 0 else -1.0
        street = street.offset_curve(side * (width / 2 + 15))
    middle = street.interpolate(street.project(at))
    return shapely.union_all([street.buffer(width / 2), shapely.Polygon(blob + (middle.x, middle.y))]).buffer(20).buffer(-20)


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farmhouses among the fields, under thatch."""
    out = []
    for farm in farms(water, near, FARMS, seed=1185):
        out.append(roofed(Building(inner(shapely.Polygon(farm.shape.exterior), 0.45), "kayabuki", farm.height * 0.7, farm.start, farm.end, seed=farm.seed, paved=False), 0.95))
    return out
