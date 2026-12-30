"""The houses of Los Angeles before today's, and the year the city reached each street block.

The city reached a block in the year that the outlines drawn by hand in content/los_angeles/geography.yaml give, for
the pueblo and the town of the 19th century, or else in the year of the oldest of today's buildings in it (the 15th
in a hundred), from the assessor's roll. Most houses built before 1940 still stand, so the second way follows the city's
growth street by street. Before today's buildings there stood older houses, laid out here along the edges of the
blocks: on ground where today's building came long after the city reached it, where nothing stands today, or where a
freeway, a park or a stadium took the ground. They end when today's buildings, a clearance or a freeway take their
ground. Their looks follow the city's history, from adobe to brick and painted boards, bungalows and stucco. Their
places, sizes and years are estimates.

The Tongva villages and the first pueblo by the river are laid out by rule (city/quarters.py), and so are the ranch
houses of the country.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.mexico_city.work import spread
from atlas.derivations.moscow.fabric import lanes
from atlas.importers.osm import Feature

# Half the width of the streets that cut the land into blocks. Freeways do not: they came after the houses.
STREETS = {"trunk": 10, "primary": 9, "secondary": 8, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5,
           "pedestrian": 4, "trunk_link": 4, "primary_link": 4, "secondary_link": 4}
SMALLEST = 150
# A block's year from today's buildings in it: this share of them are older. Fewer than MANY give their middle one.
OLDEST, MANY = 0.15, 6
# A block inside a drawn outline takes the outline's year unless its own buildings are this many years younger.
ROUGH = 40
# A building of today that came this many years after the city reached its ground had a house before it, within so
# many metres of the middle and further out. Far out the wait is longer, which keeps the city's files small.
FIRST = ((6_000, 15), (9_000, 25), (99_000, 45))
# Metres along the street and deep, metres back from the street, and the gap between neighbours: in the business
# district, and of the houses of the rest of the city.
CORE, HOUSE = (9.0, 22.0, 0.0, 0.0), (15.0, 13.0, 5.5, 2.2)


@dataclass(frozen=True)
class Plots:
    """How houses line the blocks: the size of a lot in the business district and elsewhere, the years over which a block
    that the town reached filled, and the shortest time a house is drawn for."""

    core: tuple[float, float, float, float] = CORE
    house: tuple[float, float, float, float] = HOUSE
    over: tuple[int, int] = (6, 14)
    shortest: int = 4


# A house lasted about this long before another took its lot: in the business district, and elsewhere.
LASTS = ((30, 60), (60, 110))
# The share of lots built on by each year in the ground the town had reached: the adobe town stood among gardens,
# vineyards and corrals until the boom of the 1880s.
FILLED = np.array([[1781, 0.0], [1850, 0.3], [1870, 0.45], [1887, 0.75], [1905, 0.95], [1930, 1.0]])
# Lots nobody builds on today were cleared for parking in the business district, and elsewhere later.
EMPTIED = ((1930, 1975), (1950, 2005))


def blocks(features: list[Feature], area: BaseGeometry, closed: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets inside `area`, without `closed` land."""
    strips = []
    for f in features:
        half = STREETS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        strips.append(f)
    size = -(-len(strips) // 64)

    def buffered(n: int) -> BaseGeometry:
        mine = [place.plane(f.shape).buffer(STREETS[f.tags["highway"]], quad_segs=2) for f in strips[n * size:(n + 1) * size]]
        return shapely.union_all(mine)

    roads = shapely.union_all([*spread(buffered, 64), closed])
    window = area.intersection(shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF))
    found = [p for p in place.polygons(window.difference(roads)) if p.area > SMALLEST]
    # Large blocks of today, such as a campus or a yard, were crossed by lanes that are gone.
    return [q for p in found for q in lanes(p, apart=110) if q.area > SMALLEST]


def block_years(found: list[shapely.Polygon], middles: np.ndarray, known: np.ndarray, growth: Growth, core) -> np.ndarray:
    """The year the city reached each block, 0 where it had not: the drawn outlines', or else that of the oldest of
    today's buildings in it, whichever is earlier."""
    tree = shapely.STRtree(found)
    house, block = tree.query(shapely.points(middles), predicate="within")
    out = np.zeros(len(found), int)
    dated = known[house] > 0
    order = np.argsort(block[dated], kind="stable")
    by_block = np.split(known[house][dated][order], np.flatnonzero(np.diff(block[dated][order])) + 1)
    keys = np.unique(block[dated][order])
    for b, years in zip(keys.tolist(), by_block, strict=True):
        out[b] = int(np.quantile(years, OLDEST)) if len(years) >= MANY else int(np.median(years))
    for i, shape in enumerate(found):
        middle = shape.representative_point()
        drawn = growth.year(middle)
        # The drawn outlines are rough, so a block whose buildings are all much younger keeps their year, which leaves
        # the town's edge as ragged as its streets were. The business district takes the outlines' years throughout.
        if drawn is not None and (out[i] == 0 or drawn < out[i]) and (out[i] - drawn <= ROUGH or out[i] == 0 or core.contains(middle)):
            out[i] = drawn
    return out


def lined(found: list[shapely.Polygon], reached: np.ndarray, today: list[Building], zones: dict, cleared: list[tuple[BaseGeometry, int, int]],
          open_: BaseGeometry, seed: int = 1781, looks: Callable[..., Building] | None = None, filled: np.ndarray | None = None, plots: Plots = Plots()) -> list[Building]:
    """Houses along the edges of the blocks the city reached, before today's buildings or where none stand. `zones` are
    prepared. Another city gives its own `looks`, called as `house`, its own share of lots `filled` by each year and its `plots`."""
    looks, filled = looks or house, FILLED if filled is None else filled
    core = zones["core"]
    parks = prep(open_)
    shapes = np.array([b.shape for b in today])
    starts = np.array([b.start for b in today])
    tree = shapely.STRtree(shapes)
    areas = np.array([shapely.make_valid(a) for a, _, _ in cleared])
    spans = np.array([(first, last) for _, first, last in cleared]).reshape(-1, 2)
    cleared_tree = shapely.STRtree(areas)
    todo = [(block, year) for block, year in zip(found, reached.tolist(), strict=True) if year]
    size = -(-len(todo) // 96)

    def laid(n: int) -> list[Building]:
        own = np.random.default_rng(seed + n)
        lots, firsts, kinds = [], [], []
        for block, year in todo[n * size:(n + 1) * size]:
            dense = core.contains(block.representative_point())
            wide, deep, back, gap = plots.core if dense else plots.house
            inner = block.buffer(-back, join_style="mitre") if back else block
            for piece in place.polygons(inner):
                for shape in rows(piece, wide, deep, own):
                    if gap:
                        shape = shape.buffer(-gap / 2, join_style="mitre")
                    shape = clean(shape, 0.3)
                    if shape is None or shape.area < 40 or parks.contains(shape.centroid):
                        continue
                    first = year + int(own.integers(0, plots.over[0 if dense else 1]))
                    # Early on most lots were gardens, vineyards and corrals, built on as the town filled.
                    lots.append(shape)
                    firsts.append(max(first, int(np.interp(own.random(), filled[:, 1], filled[:, 0]))))
                    kinds.append(dense)
        if not lots:
            return []
        lots_ = np.array(lots)
        # What stands on each lot today, and how much of the lot it takes.
        lot, other = tree.query(lots_, predicate="intersects")
        share = shapely.area(shapely.intersection(lots_[lot], shapes[other])) / shapely.area(lots_[lot])
        big = share > 0.1
        taken = np.full(len(lots), place.NOW)
        np.minimum.at(taken, lot[big], starts[other[big]])
        near_lot, near_other = tree.query(lots_, predicate="dwithin", distance=8.0)
        beside = np.full(len(lots), place.NOW)
        np.minimum.at(beside, near_lot, starts[near_other])
        ends = np.full(len(lots), place.NOW)
        i_, which = cleared_tree.query(lots_, predicate="intersects")
        most = shapely.area(shapely.intersection(lots_[i_], areas[which])) > 0.3 * shapely.area(lots_[i_])
        np.minimum.at(ends, i_[most], own.integers(spans[which[most], 0], spans[which[most], 1] + 1))
        out = []
        for i, (shape, first, dense) in enumerate(zip(lots, firsts, kinds, strict=True)):
            middle = shape.centroid
            # Far out, only where today's building came long after the city reached its ground does a house before it show.
            wait = next(w for reach, w in FIRST if max(abs(middle.x), abs(middle.y)) < reach)
            if taken[i] < place.NOW:
                # Today's building was the first on its ground, or came after one or more older houses.
                if taken[i] <= first + wait:
                    continue
                end = int(taken[i])
            elif beside[i] <= first + wait and ends[i] == place.NOW:
                # A yard beside a house that still stands.
                continue
            elif beside[i] < place.NOW:
                end = int(beside[i])
            else:
                end = int(own.integers(*EMPTIED[0 if dense else 1]))
            out += _lot(shape, first, min(end, int(ends[i])), dense, zones, own, looks, plots.shortest)
        return out

    return [b for part_ in spread(laid, 96) for b in part_]


def _lot(shape: shapely.Polygon, start: int, end: int, dense: bool, zones: dict, rng: np.random.Generator, looks: Callable[..., Building],
         shortest: int = 4) -> list[Building]:
    """One house after another on a lot until `end`."""
    out = []
    lasts = LASTS[0 if dense else 1]
    while end - start >= shortest:
        until = end if end - start < lasts[1] else start + int(rng.integers(*lasts))
        out.append(looks(shape, start, until, dense, zones, rng))
        start = until
    return out


def house(shape: shapely.Polygon, start: int, end: int, dense: bool, zones: dict, rng: np.random.Generator) -> Building:
    """A house of its time: adobe under flat roofs of tar until the 1850s, then brick in the business district and
    painted boards elsewhere, bungalows from about 1905, and stucco from about 1920."""
    seed = int(rng.integers(1, 32000))
    if start < 1850:
        return Building(shape if dense else part(shape, rng), "adobe", rng.uniform(3.4, 4.6), start, end, seed=seed, paved=start > 1830)
    if dense:
        if start < 1885:
            kind = "adobe" if start < 1865 and rng.random() < 0.5 else "brick"
            return Building(shape, kind, rng.uniform(4, 9), start, end, seed=seed)
        if start < 1905:
            return Building(shape, "redbrick" if rng.random() < 0.6 else "victorian", rng.uniform(8, 19), start, end, seed=seed)
        return Building(shape, "portland" if rng.random() < 0.55 else "redbrick", rng.uniform(12, 40) if start < 1957 else rng.uniform(15, 60), start, end, seed=seed)
    if start < 1870:
        if rng.random() < 0.5:
            return Building(part(shape, rng), "adobe", rng.uniform(3.4, 4.6), start, end, seed=seed)
        return roofed(Building(part(shape, rng), "pastel", rng.uniform(4, 5.5), start, end, seed=seed), 0.7)
    if start < 1906:
        tall = rng.uniform(7, 10) if zones["bunker_hill"].contains(shape.centroid) else rng.uniform(4.5, 7)
        return roofed(Building(shape, "pastel", tall, start, end, seed=seed), 0.9)
    if start < 1923:
        return roofed(Building(shape, "wooden", rng.uniform(3.6, 4.8), start, end, seed=seed), 0.45)
    if start < 1942:
        return roofed(Building(shape, "whitewashed", rng.uniform(3.6, 4.8), start, end, seed=seed), 0.4)
    return roofed(Building(shape, "jutaku", rng.uniform(3.4, 4.4), start, end, seed=seed), 0.3)


def villages(entries: list[dict], closed: BaseGeometry, seed: int = 1000) -> list[Building]:
    """The Tongva villages: round houses of willow poles under thatch of tule, laid out by rule, as many in each age as
    the village is thought to have had."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        shape = shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(x, y).buffer(entry["radius"], 12), 1.0, rng.uniform(0.55, 0.85)),
                                        rng.uniform(0, 180))
        found.append(Quarter(entry["name"], shape, years, shares, 500))
    return laid_out(found, closed, [], _hut, turns=(), rng=rng, lot=500, block=6000, lasts=(30, 80))


def _hut(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    middle = shape.representative_point()
    hut = shapely.geometry.polygon.orient(middle.buffer(rng.uniform(3.2, 4.4), 3))
    return roofed(Building(hut, "hut", rng.uniform(1.8, 2.4), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.1)


def pueblo(entries: list[dict], closed: BaseGeometry, seed: int = 1782) -> list[Building]:
    """The first pueblo by the river and the houses of the mission's people, laid out by rule."""
    found = quarters(entries, lot=420)
    return laid_out(found, closed, [], _adobe, turns=(), rng=np.random.default_rng(seed), lot=420, block=3000, lasts=(25, 50))


def _adobe(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return Building(part(shape, rng), "adobe", rng.uniform(3.2, 4.2), start, end, seed=int(rng.integers(1, 32000)), paved=False)


def ranchos(entries: list[dict], seed: int = 1784) -> list[Building]:
    """The adobe houses of the ranchos, each around its court, at the places that history names."""
    rng = np.random.default_rng(seed)
    out = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, entry.get("size", 24), entry.get("size", 24) * 0.8, rng.uniform(0, 90)))
        out.append(roofed(Building(courtyard(shape, 6), "farm", rng.uniform(4, 5.5), place.year(entry["from"]), place.year(entry["to"]),
                                   seed=int(rng.integers(1, 32000)), paved=False), 0.32))
    return out
