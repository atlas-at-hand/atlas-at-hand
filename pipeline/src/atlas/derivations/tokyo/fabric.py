"""The houses of Edo and of Tokyo before today's, of which nobody knows each one, so all of them are estimates.

The townspeople's quarters stand as rows of shops and houses along today's streets, with tenements in the yards behind,
as most streets of the low city still run where Edo's ran. The warriors' estates are lots of a thousand square metres
and more, each with long houses along its walls and a hall inside. After 1868 the estates were cut up, and wooden houses
stand in rows along today's streets there too. A great fire ends what stood in its area, and new houses go up a few
years later. Beyond the core (`core`), the outlines of today's houses, joined and smoothed, stand for the houses
before them, from the year the town reached them.

The work runs in forked workers, one block of the town at a time, each with dice of its own, so a run gives the same
houses whatever worker takes a block.
"""

from __future__ import annotations

import dataclasses

import gc
import multiprocessing
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed, tile_of
from atlas.derivations.city.lots import Growth, box_around, courtyard, halves, lots
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.london.fabric import rows
from atlas.derivations.tokyo.modern import FAR, WORKERS
from atlas.importers.osm import Feature

# Half the width of today's streets that houses line, in metres.
STREETS = {"trunk": 10, "primary": 9, "secondary": 8, "tertiary": 6.5, "unclassified": 4, "residential": 3.2, "living_street": 2.5, "pedestrian": 3,
           "service": 2}
# Metres along the street and behind it: a few shops of Edo side by side, and a wooden house of later Tokyo.
SHOPS, HOUSES = (13.0, 12.0), (15.0, 11.0)
# The yards behind the shops filled with tenements.
YARD = (95, 0.55)
# The new government took over the estates of the lords and the shogun's men between these years.
MEIJI = (1868, 1895)
# Houses that stood through these years were built again on the same ground after about so many years.
REBUILT = {1657: (1, 6), 1923: (1, 7), 1945: (2, 9)}
# Metres from the middle within which the houses before today's are laid out one by one, and other places with the
# metres around them: Asakusa and Shiba. Farther out, today's outlines closer than twice OUTER metres join into one
# block of older houses, and beyond modern.FAR those closer than twice FAR_OUTER.
CORE, OUTER, FAR_OUTER = 3300.0, 3.0, 6.0
AROUND = [((35.7140, 139.7960), 1500.0), ((35.6570, 139.7480), 900.0)]


def core(middle: tuple[float, float] = (0.0, 0.0), radius: float = CORE, around: list = AROUND) -> BaseGeometry:
    """Where the houses before today's are laid out one by one, by default in Tokyo."""
    return shapely.union_all([shapely.Point(middle).buffer(radius, 64), *(shapely.Point(place.spot(at)).buffer(r, 32) for at, r in around)])


class Fires:
    """The great fires, each with its year, its area and the share of the houses in it that burned."""

    def __init__(self, entries: list[dict]):
        self.fires = sorted(((int(e["year"]), prep(shapely.union_all([place.area(a) for a in e["areas"]])), e.get("share", 1.0)) for e in entries), key=lambda f: f[0])

    def spans(self, start: int, end: int, at: shapely.Point, rng: np.random.Generator) -> Iterator[tuple[int, int]]:
        """The years of each house that stood on a place from `start` until `end`, one after the other."""
        for year, area, share in self.fires:
            if start < year < end and area.contains(at) and rng.random() < share:
                if year - start >= 4:
                    yield start, year
                start = year + int(rng.integers(*REBUILT.get(year, (2, 6))))
        if end - start >= 4:
            yield start, end

    def burned(self, year: int) -> BaseGeometry:
        return shapely.union_all([area.context for y, area, _ in self.fires if y == year])


def reached(growth: Growth, at: shapely.Point, rng: np.random.Generator) -> int | None:
    """As Growth.year, with the dice of the block."""
    last = growth.steps[0][0] - growth.before
    for year, shape in growth.steps:
        if shape.contains(at):
            return int(rng.integers(last, year))
        last = year
    return None


# What the workers share: the jobs with their items, and the town's growth and fires.
_SHARED: dict = {}


def lay_out(growth: Growth, fires: Fires, **parts: list) -> dict[str, list[Building]]:
    """The houses of several parts of the town at once, in forked workers. Each part is a list of items for the job of
    the same name in JOBS. Every item has dice of its own, so the houses come out the same whatever worker takes it."""
    turns = []
    for name, items in parts.items():
        # Some items take much longer than others, so each worker gets several turns.
        step = max(1, len(items) // (WORKERS * 2))
        turns += [(name, first, min(first + step, len(items))) for first in range(0, len(items), step)]
    _SHARED.update(parts=parts, growth=growth, fires=fires)
    out: dict[str, list[Building]] = {name: [] for name in parts}
    try:
        gc.freeze()
        with ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("fork")) as pool:
            for (name, _, _), houses in zip(turns, pool.map(_turn, turns, chunksize=1), strict=True):
                out[name] += houses
        return out
    finally:
        _SHARED.clear()


def _turn(turn: tuple[str, int, int]) -> list[Building]:
    name, first, last = turn
    job, seed = JOBS[name]
    items, growth, fires = _SHARED["parts"][name], _SHARED["growth"], _SHARED["fires"]
    return [b for i in range(first, last) for b in job(items[i], np.random.default_rng((seed, i)), growth, fires)]


def streets(features: list[Feature], area: BaseGeometry) -> BaseGeometry:
    """Today's streets inside an area, as ground without houses."""
    shapely.prepare(area)
    strips = []
    for f in features:
        half = STREETS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        line = place.plane(f.shape)
        if area.intersects(line):
            strips.append(line.buffer(half, quad_segs=2))
    return shapely.union_all(strips)


def blocks(area: BaseGeometry, closed: BaseGeometry) -> list[shapely.Polygon]:
    return [p for p in place.polygons(area.difference(closed)) if p.area > 150]


def _tenements(block: shapely.Polygon, deep: float, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    """Long low tenements in the yard behind the shops."""
    inner = block.buffer(-deep - 2.0)
    for part in place.polygons(inner):
        for piece in halves(part, YARD[0], 1.5, rng):
            if rng.random() < YARD[1]:
                outline = clean(piece, 0.8)
                if outline is not None and outline.area > 30:
                    yield outline


def townspeople(blocks_: list[shapely.Polygon], growth: Growth, fires: Fires) -> list[Building]:
    """Rows of shops along the streets of the townspeople's quarters, and tenements behind them."""
    return lay_out(growth, fires, shops=blocks_)["shops"]


def _shops(block: shapely.Polygon, rng: np.random.Generator, growth: Growth, fires: Fires) -> list[Building]:
    out = []
    shapes = [(s, 10.5) for s in rows(block, *SHOPS, rng)]
    if block.area > 4000:
        shapes += [(s, 5.0) for s in _tenements(block, SHOPS[1], rng)]
    for shape, tall in shapes:
        at = shape.centroid
        first = reached(growth, at, rng)
        if first is None:
            continue
        for start, end in fires.spans(first, place.NOW, at, rng):
            kind = "machiya" if start < 1924 else "mokuzo"
            height = rng.uniform(tall * 0.6, tall * 0.8) if kind == "machiya" else rng.uniform(6, 9)
            out.append(roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.5))
    return out


def estates(area: BaseGeometry, growth: Growth, fires: Fires) -> list[Building]:
    """The estates of lords and retainers: long houses along the walls of each lot, and a hall inside the large ones."""
    return lay_out(growth, fires, estates=place.polygons(area))["estates"]


def _lords(piece: shapely.Polygon, rng: np.random.Generator, growth: Growth, fires: Fires) -> list[Building]:
    out = []
    for lot in lots(piece, block=14_000, lot=1600, gap=6, rng=rng):
        at = lot.representative_point()
        first = reached(growth, at, rng)
        if first is None or first >= MEIJI[0]:
            continue
        ends = int(rng.integers(*MEIJI))
        parts = place.polygons(lot.buffer(-1.5, join_style="mitre"))
        if not parts:
            continue
        wall = shapely.geometry.polygon.orient(max(parts, key=lambda p: p.area))
        ring = courtyard(wall, 5.5)
        corners = box_around(lot)
        sides = np.hypot(*(corners[1] - corners[0])), np.hypot(*(corners[2] - corners[1]))
        hall = None
        if lot.area > 900 and min(sides) > 26:
            turn = float(np.degrees(np.arctan2(*(corners[1] - corners[0]))))
            middle = lot.centroid
            hall = shapely.geometry.polygon.orient(place.rectangle(middle.x, middle.y, sides[0] * 0.42, sides[1] * 0.38, turn))
            if not lot.buffer(-8).contains(hall):
                hall = None
        for start, end in fires.spans(first, ends, at, rng):
            seed_ = int(rng.integers(1, 32000))
            out.append(roofed(Building(ring if ring.interiors else wall, "yashiki", rng.uniform(3.6, 4.6), start, end, seed=seed_), 0.55))
            if hall is not None:
                out.append(roofed(Building(hall, "yashiki", rng.uniform(4.5, 6), start, end, seed=seed_ + 1), 0.6))
    return out


def temples(entries: list, growth: Growth, fires: Fires, seed: int = 1625) -> list[Building]:
    """The halls of the lesser temples in the temple quarters."""
    rng = np.random.default_rng(seed)
    out = []
    for lot in lots(shapely.union_all([place.area(a) for a in entries]), block=9000, lot=1400, gap=6, rng=rng):
        at = lot.representative_point()
        first = reached(growth, at, rng)
        if first is None or rng.random() < 0.3:
            continue
        corners = box_around(lot)
        sides = np.hypot(*(corners[1] - corners[0])), np.hypot(*(corners[2] - corners[1]))
        turn = float(np.degrees(np.arctan2(*(corners[1] - corners[0]))))
        middle = lot.centroid
        hall = shapely.geometry.polygon.orient(place.rectangle(middle.x, middle.y, min(sides[0] * 0.45, 22), min(sides[1] * 0.45, 22), turn))
        if not lot.contains(hall):
            continue
        for start, end in fires.spans(max(first, 1600), place.NOW, at, rng):
            out.append(roofed(Building(hall, "jiin", rng.uniform(4.5, 7), start, end, seed=int(rng.integers(1, 32000))), 0.95))
    return out


def later(blocks_: list[shapely.Polygon], growth: Growth, fires: Fires) -> list[Building]:
    """Wooden houses in rows along today's streets where estates or fields were before, from the years the town reached them."""
    return lay_out(growth, fires, wooden=blocks_)["wooden"]


def _wooden(block: shapely.Polygon, rng: np.random.Generator, growth: Growth, fires: Fires) -> list[Building]:
    out = []
    for shape in rows(block, *HOUSES, rng):
        at = shape.centroid
        first = reached(growth, at, rng)
        if first is None:
            continue
        first = max(first, MEIJI[0] + int(rng.integers(5, 40)))
        for start, end in fires.spans(first, place.NOW, at, rng):
            out.append(roofed(Building(shape, "mokuzo", rng.uniform(5.5, 8), start, end, seed=int(rng.integers(1, 32000))), 0.5))
    return out


def before_blocks(today: list[Building], middle: BaseGeometry | None = None) -> list[list[Building]]:
    """Beyond the core, the houses before today's, in groups for the job `older`: low wooden ones on the same ground,
    today's outlines joined into blocks. Each group is a quarter of a tile of the map."""
    inside = prep(core() if middle is None else middle)
    groups: dict[tuple[int, int], list[Building]] = {}
    for b in today:
        at = b.shape.centroid
        if not inside.contains(at) and not (b.shape.area > 3000 and b.kind in ("hall", "slab", "glass")):
            groups.setdefault(tile_of(at.x * 2, at.y * 2), []).append(b)
    return list(groups.values())


def _older(group: list[Building], rng: np.random.Generator, growth: Growth, fires: Fires) -> list[Building]:
    shapes = [b.shape for b in group]
    far = float(np.hypot(*shapes[0].centroid.coords[0])) > FAR
    join, smooth = (FAR_OUTER, 9.0) if far else (OUTER, 4.0)
    whole = shapely.union_all([s.buffer(join, quad_segs=1, join_style="mitre") for s in shapes]).buffer(-join, join_style="mitre")
    tree = shapely.STRtree(shapely.centroid(np.array(shapes)))
    out = []
    for part in place.polygons(whole):
        if part.area < 40:
            continue
        inside = tree.query(part, predicate="contains")
        if not len(inside):
            continue
        at = part.representative_point()
        first = reached(growth, at, rng)
        # The old houses stand until half of today's have come. The other half come then too (`after_older`).
        last = int(np.median([group[i].start for i in inside]))
        if first is None or last - first < 12:
            continue
        shape = clean(part.simplify(smooth), 1.0)
        if shape is None:
            continue
        for start, end in fires.spans(first, last, at, rng):
            kind = "machiya" if start < 1868 else "mokuzo"
            out.append(roofed(Building(shape, kind, rng.uniform(4.5, 6.5), start, end, seed=int(rng.integers(1, 32000))), 0.45))
    return out


def after_older(today: list[Building], older: list[Building], seed: int = 1926) -> list[Building]:
    """Today's houses that stand where a block of older ones stood go up when the block ends, or later: a block of
    older houses joins many of today's, and without this the map would show their ground bare for years."""
    rng = np.random.default_rng(seed)
    ends: dict[int, tuple[shapely.Polygon, int]] = {}
    for b in older:
        key = id(b.shape)
        ends[key] = (b.shape, max(b.end, ends.get(key, (None, 0))[1]))
    shapes = [shape for shape, _ in ends.values()]
    if not shapes:
        return today
    years = np.array([end for _, end in ends.values()])
    middles = shapely.centroid(np.array([b.shape for b in today]))
    block, house = shapely.STRtree(middles).query(np.array(shapes), predicate="contains")
    for i, j in zip(block.tolist(), house.tolist(), strict=True):
        if today[j].start < years[i]:
            today[j].start = min(int(years[i] + rng.integers(0, 4)), 2025)
    return today


def _hut(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A farmhouse under a thatched roof, or before the written record a house dug into the ground."""
    corners = box_around(shape)
    turn = float(np.degrees(np.arctan2(*(corners[1] - corners[0]))))
    middle = shape.centroid
    if start < 600:
        size = rng.uniform(5, 7)
        house = place.rectangle(middle.x, middle.y, size, size, turn)
        return roofed(Building(shapely.geometry.polygon.orient(house), "hut", rng.uniform(0.6, 1.0), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.3)
    house = place.rectangle(middle.x, middle.y, rng.uniform(14, 20), rng.uniform(8, 11), turn)
    return roofed(Building(shapely.geometry.polygon.orient(house), "hut", rng.uniform(2.6, 3.4), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.1)


def medieval(buildings: list[Building], until: int) -> list[Building]:
    """Before Ieyasu came, the town was of low houses under roofs of thatch or boards, whatever stood there later. They
    give way to the later house within 50 years of his coming. A larger outline, or one around a yard, holds one such
    house in its middle."""
    out = []
    for b in buildings:
        if b.start >= until or b.kind == "hut":
            out.append(b)
            continue
        change = min(b.end, until + b.seed % 50)
        shape = b.shape
        if shape.interiors or shape.area > 220:
            corners = box_around(shape)
            turn = float(np.degrees(np.arctan2(*(corners[1] - corners[0]))))
            middle = shape.representative_point() if shape.interiors else shape.centroid
            shape = shapely.geometry.polygon.orient(place.rectangle(middle.x, middle.y, 12 + b.seed % 6, 8 + b.seed % 3, turn))
        out.append(roofed(Building(shape, "hut", 2.6 + (b.seed % 9) * 0.1, b.start, change, seed=b.seed, paved=False), 1.0))
        if b.end > change:
            out.append(dataclasses.replace(b, start=change))
    return out


def villages(entries: list[dict], closed: BaseGeometry, seed: int = 1300) -> list[Building]:
    """Farming villages, and the settlements before the written record."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.15, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach * 1.3, y + np.sin(turns) * reach / 1.3])).buffer(20).buffer(-20)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        found.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 700))
    return laid_out(found, closed, [], _hut, turns=(), rng=rng, lot=700, block=2400, lasts=(150, 300))


# The jobs of lay_out, each with the seed of its dice.
JOBS = {"shops": (_shops, 1603), "estates": (_lords, 1635), "wooden": (_wooden, 1890), "older": (_older, 1925)}
