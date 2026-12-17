"""The houses of Kyoto before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Heian-kyō's blocks hold either the mansion of a court family, its halls joined by corridors behind an earthen wall, or
the houses of commoners along the streets with gardens and fields behind them. The medieval towns keep to the fronts of
the old blocks too. After Hideyoshi rebuilt the city the lots lie between today's lanes, most of which are his, and a
house of the town is a machiya: narrow on the street and deep behind it, under grey tiles.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.ops import substring

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import box_around, courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.kyoto import grid, noise
from atlas.importers.osm import Feature

# The Ōnin war, Hideyoshi's new city, and Meiji: houses changed with each.
TURNS = (1467, 1590, 1868)
# A house of wood lasted a few generations before fire or age took it. Longer spans here keep the files small.
LASTS = (150, 350)
# How deep the houses along a street of the old plan reach into the block, in metres, then and in the Middle Ages.
DEEP, MEDIEVAL_DEEP = 17, 14
# A street is drawn while at least this many houses stand beside it, and no longer than this year. Today's streets take over then.
BESIDE, STREETS_UNTIL, LAID_OUT = 3, 1590, 850
# A street is drawn only where at least so many of its pieces between crossings are in use end to end.
TOGETHER = 4
# Gaps in the years of a street shorter than this close, and spells shorter than this are left out.
GAP, SPELL = 25, 15
# A piece of a medieval street beyond the old plan, in metres.
PIECE = 120.0
# From this year on, the streets of the plan are at most so wide.
NARROWED, NARROW = 1250, 9.0
# The roads across the empty west that stayed in use, as paths of this width: Sanjō and Shijō to Saga and Matsuo,
# Shichijō to Katsura, and the Suzaku avenue to the south.
KEPT, PATH = {"Sanjō", "Shijō", "Shichijō", "Suzaku"}, 5.0
LANES = {"residential", "living_street", "pedestrian", "unclassified", "tertiary", "footway", "path", "service"}
PATHS = {"footway", "path", "service", "pedestrian"}
# Today's avenues that were cleared of houses against fire in 1945, and the year the other wide streets were.
FIREBREAKS = ("五条通", "御池通", "堀川通")
WIDENED = 1912
# How far into a fire's area, in metres, the chance that a house burned grows from a half to three in four.
EDGE = 40 / np.log(3)
# The chance that a burned house stands again in each year after the fire, until it does.
REBUILT = 0.55
# How far from a street of the old plan its blocks' gardens and fields can begin, in metres.
YARD = 3.0
# The towns' drawn edges move in and out by about so many metres, over about so many.
WAVY, WAVE = 140.0, 700.0
# How far into a town its last lots to fill reach, and the size of the patches in which the wards of the old plan filled
# and emptied and of the gardens and fields among the later towns, in metres.
EDGE_DEPTH, PATCH, FIELDS = 250.0, 420.0, 650.0
# How far beyond the towns houses line the roads out, and how far from the road on either side.
OUT, ROADSIDE = 600.0, 32.0
# Half the width of a medieval street beyond the old plan.
STREET_HALF = 3.0
WIDE = {"secondary", "primary", "trunk"}
FARMS = (((700, 1200, 1700, 1990), 260, (9, 14)),)
ROADS = {"trunk", "primary", "secondary", "tertiary"}
STREAMS = {"river", "canal", "stream"}
NEAR = 500


def patchy(seed: int, weight: float = 0.7) -> Callable[[Quarter, list[shapely.Polygon], np.random.Generator], np.ndarray]:
    """Ranks for the lots of a quarter that fill and empty it in patches of a few blocks, not evenly over it."""

    def ranks(_: Quarter, lots_: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        x, y = shapely.get_coordinates(shapely.centroid(lots_)).T
        return even(weight * noise.share(x, y, PATCH, seed) + (1 - weight) * rng.random(len(x)))

    return ranks


def even(values: np.ndarray) -> np.ndarray:
    """Each value's place among them, as an even share between 0 and 1."""
    out = np.empty(len(values))
    out[np.argsort(values, kind="stable")] = (np.arange(len(values)) + 0.5) / max(1, len(values))
    return out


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

    return out + laid_out(found, closed, geography["gardens"], build, turns=TURNS[:1], rng=rng, lot=140, block=900, lasts=LASTS, ranks=patchy(795))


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
    """The blocks of the old plan, and the ground of the medieval towns beyond it, but for their streets: where no house
    stands, gardens and fields, not trodden ground. The palace's and the temples' blocks are left out."""
    plan = _plan()
    beyond = []
    for entry in geography["medieval"]:
        area = place.area(entry["area"]).difference(plan)
        if lines := _beyond(features, area):
            beyond.append(area.difference(shapely.union_all(lines).buffer(STREET_HALF + YARD)))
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

    return laid_out(found, closed, geography["gardens"], build, turns=TURNS[:2], rng=rng, lot=120, block=900, lasts=LASTS, ranks=patchy(1339, weight=0.92))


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


def streets(geography: dict, features: list[Feature], houses: list[Building]) -> list[dict]:
    """The streets of the old plan, and of the medieval towns beyond it, each piece for the years in which houses stood
    beside it. Where nobody lived the streets went back to the fields, but for a few roads across the empty west of the
    plan, which stay as paths. In the Middle Ages fields and houses took most of the width of the great avenues."""
    first = min(place.year(e["levels"][0][0]) for e in geography["heian"])
    years = np.arange(first, STREETS_UNTIL)
    palace: set[tuple] = set()
    for entry in geography["heian"]:
        if entry.get("style") in ("palace", "precinct"):
            for spec in entry["blocks"]:
                for side in (["east", "west"] if spec["side"] == "both" else [spec["side"]]):
                    palace |= {key for key, _ in grid.blocks(side, spec["rows"], spec["columns"])}
    # Each piece: its line, its width, how deep the houses beside it reach, and whether it stays as a path.
    pieces = [(street.line, street.width, DEEP, street.name in KEPT) for street in grid.streets() if not all(key in palace for key in street.beside)]
    plan = _plan()
    for entry in geography["medieval"]:
        for line in _beyond(features, place.area(entry["area"]).difference(plan)):
            cuts = np.linspace(0, line.length, max(2, round(line.length / PIECE) + 1))
            pieces += [(substring(line, a, b), STREET_HALF * 2, MEDIEVAL_DEEP, False) for a, b in itertools.pairwise(cuts)]
    # The walls of the temples on the plan stand alone and keep no street open.
    temples = shapely.union_all([shape.buffer(1) for shape, _, _ in precincts(geography)])
    # Nor do the farmhouses of the villages, which had their own paths.
    early = [b for b in houses if b.start < STREETS_UNTIL and b.kind != "kayabuki" and not temples.contains(b.shape)]
    starts = np.clip(np.array([b.start for b in early]) - first, 0, len(years))
    ends = np.clip(np.array([b.end for b in early]) - first, 0, len(years))
    zones = [line.buffer(width / 2 + deep + 4, cap_style="flat") for line, width, deep, _ in pieces]
    which, found = shapely.STRtree([b.shape for b in early]).query(zones, predicate="intersects")
    count = np.zeros((len(pieces), len(years) + 1), int)
    np.add.at(count, (which, starts[found]), 1)
    np.add.at(count, (which, ends[found]), -1)
    lived = _together(pieces, np.cumsum(count, axis=1)[:, :-1] >= BESIDE)
    groups: dict[tuple, list] = {}
    for (line, width, _, kept), on in zip(pieces, lived, strict=True):
        if width > STREET_HALF * 2:
            # The whole plan was laid out at once, and its streets stood open for a generation before the wards filled or emptied.
            on = on | (years < LAID_OUT)
        on = _steady(on)
        runs = []
        for start, end in _runs(on, years):
            runs += [(start, min(end, NARROWED), width), (max(start, NARROWED), end, min(width, NARROW))]
        if kept:
            runs += [(start, end, PATH) for start, end in _runs(~on & (years >= LAID_OUT), years)]
        for start, end, wide in runs:
            if end > start:
                groups.setdefault((start, end, round(wide, 1)), []).append(line)
    out = []
    for (start, end, width), lines in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(lines))):
            out.append({"from": start, "to": end, "width": width, "surface": "earth", "points": np.round(np.array(piece.coords), 1).tolist()})
    return out


def _together(pieces: list[tuple], lived: np.ndarray) -> np.ndarray:
    """Pieces of street only in the years in which they join at least TOGETHER pieces in use, end to end: a lone house
    or two by a stretch of the old plan kept no street open."""
    ends = np.array([[*line.coords[0], *line.coords[-1]] for line, *_ in pieces]).reshape(-1, 2)
    pairs = cKDTree(ends).query_pairs(3.0, output_type="ndarray") // 2
    pairs = pairs[pairs[:, 0] != pairs[:, 1]]
    out = np.zeros_like(lived)
    for year in range(lived.shape[1]):
        on = lived[:, year]
        if not on.any():
            continue
        links = pairs[on[pairs[:, 0]] & on[pairs[:, 1]]]
        graph = coo_matrix((np.ones(len(links)), (links[:, 0], links[:, 1])), shape=(len(pieces), len(pieces)))
        _, label = connected_components(graph, directed=False)
        sizes = np.bincount(label[on], minlength=len(pieces))
        out[:, year] = on & (sizes[label] >= TOGETHER)
    return out


def _steady(on: np.ndarray) -> np.ndarray:
    """Years with a street, without gaps shorter than a generation, and without short spells of one."""
    on = on.copy()
    for value, shortest in ((False, GAP), (True, SPELL)):
        edges = np.flatnonzero(np.diff(np.concatenate([[False], on == value, [False]]).astype(int)))
        for a, b in zip(edges[::2], edges[1::2], strict=True):
            if b - a < shortest and (value or (a > 0 and b < len(on))):
                on[a:b] = not value
    return on


def _runs(on: np.ndarray, years: np.ndarray) -> list[tuple[int, int]]:
    edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
    return [(int(years[a]), int(years[b - 1]) + 1) for a, b in zip(edges[::2], edges[1::2], strict=True)]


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

    A town fills from its busy streets out, in patches, and its last lots to fill lie at its edge and along the roads out
    of it, so that it thins outwards instead of ending on the drawn lines. Each quarter is made on its own, so that they
    can be made side by side.
    """
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    names = [entry["name"] for entry in geography["towns"]]
    found = [q for q in quarters(geography["towns"], lot=130) if q.name == name]
    seed += names.index(name)
    every = shapely.union_all([place.area(entry["area"]) for entry in geography["towns"]])
    roads = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in ROADS]
    out = _roads_out(geography, roads, every, name)
    shapely.prepare(out)
    for quarter in found:
        # Lots are laid out a little beyond the drawn edge, and only those inside the wavy edge are built on.
        others = every.difference(quarter.area)
        quarter.area = shapely.union_all([quarter.area.buffer(WAVY * 2, join_style="mitre").difference(others), out])
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]), LANES | WIDE)
    for shape, _ in cuts:
        shapely.prepare(shape)
    road_tree = shapely.STRtree(roads)

    def ranks(quarter: Quarter, lots_: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        x, y = shapely.get_coordinates(shapely.centroid(lots_)).T
        wx, wy = noise.warped(x, y, WAVY, WAVE, seed=1591)
        at = shapely.points(wx, wy)
        inside = shapely.distance(at, every.boundary) * np.where(shapely.contains(every, at), 1, -1)
        edge = np.clip(1 - inside / EDGE_DEPTH, 0, 2.5)
        _, nearest = road_tree.query_nearest(shapely.points(x, y), return_distance=True, all_matches=False)
        mix = 2.0 * noise.share(x, y, FIELDS, seed=1592) + 0.9 * edge + 0.3 * np.clip(nearest / 150, 0, 1.5) + 0.12 * rng.random(len(x))
        kept = (inside > 0) | shapely.contains_xy(out, x, y)
        ranks_ = np.full(len(x), 2.0)
        ranks_[kept] = even(mix[kept])
        return ranks_

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if end >= quarter.years[-1] and quarter.shares[-1] > 0:
            # What stands at the end of the levels stays until a street or a building of today takes its place.
            end = min([year for ground, year in cuts if ground.intersects(shape)], default=place.NOW)
        return house(styles[quarter.name], shape, start, end, rng)

    rng = np.random.default_rng(seed)
    houses = laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=(), rng=rng, lot=130, block=2600, lasts=(200, 400), ranks=ranks)
    return burned(houses, geography["fires"], np.random.default_rng(seed + 1))


def _roads_out(geography: dict, roads: list[shapely.LineString], every: BaseGeometry, name: str) -> BaseGeometry:
    """The ground along the roads out of the town of townsmen `name`, up to OUT metres from the towns, that no such town
    before it in the list reaches first and that holds no village."""
    entries = [entry for entry in geography["towns"] if entry["style"] == "machiya"]
    if name not in [entry["name"] for entry in entries]:
        return shapely.Polygon()
    index = [entry["name"] for entry in entries].index(name)
    reach = [place.area(entry["area"]).buffer(OUT) for entry in entries]
    near = shapely.STRtree(roads).query(reach[index], predicate="intersects")
    strips = shapely.union_all([roads[i].buffer(ROADSIDE, cap_style="flat", quad_segs=2) for i in near])
    villages = shapely.union_all([shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.6) for v in geography["villages"]])
    return strips.intersection(reach[index]).difference(shapely.union_all([every, villages, *reach[:index]]))


def burned(houses: list[Building], fires: list[dict], rng: np.random.Generator) -> list[Building]:
    """Houses in a great fire end in its year, and others stand on their lots from the next year on: about half of them
    after one year, most after three. The townsmen cleared the ash and built again on the same lots within months.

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
                again = int(rng.geometric(REBUILT))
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
