"""The houses of Hanoi before today's, of which nobody knows each, so they are estimates (city/quarters.py).

In the merchants' streets a house is a tube house: a lot a few metres wide on the street and twenty or more deep, with a
shop and a house in front, a court, and a second house behind it. Their lots are cut along today's streets, which keep
the old ones there. Inside the imperial city stand the halls of the court around their yards. The villages of the delta
lie in their gardens behind hedges of bamboo, each with its pond and its communal house, among the rice fields.
"""

from __future__ import annotations

import itertools
import warnings
from collections.abc import Callable
from dataclasses import replace

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.ops import substring

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.hanoi.river import Lake
from atlas.derivations.kyoto import noise
from atlas.derivations.kyoto.fabric import _runs, _steady, _village, burned, even, inner
from atlas.importers.osm import Feature

# The Mongols, the Ming, the Tây Sơn and the French: houses changed with each.
TURNS = (1259, 1410, 1789, 1885)
# In the merchants' streets the houses were rebuilt after the wars of the 1780s and in the French manner.
TUBE_TURNS = (1789, 1885)
# A house of wood and brick lasted a few generations. Longer spans keep the files small.
LASTS = (150, 320)
# How deep a tube house's lot reaches from the street, how deep its front house is, and where its back house begins.
DEEP, FRONT, BACK = 26.0, (8.0, 12.0), 15.0
# In large blocks the lots reach further back, with a third house behind a second yard: from, to, and how often.
REAR = (DEEP + 3.0, (9.0, 15.0), 0.6)
# How wide the lots on a street are, in metres.
WIDE = (3.8, 6.0)
# How far into a town its last lots to fill reach, and the size of its patches.
EDGE_DEPTH, PATCH = 180.0, 380.0
LANES = {"residential", "living_street", "pedestrian", "unclassified", "tertiary", "secondary", "primary", "service"}
ROADS = {"trunk", "primary", "secondary", "tertiary"}
STREAMS = {"river", "canal", "stream"}
# A street of the old town is drawn while at least this many houses stand beside it, until today's streets take over.
BESIDE, STREETS_UNTIL, PIECE = 4, 1890, 100.0


def _ranks(seed: int) -> Callable[[Quarter, list[shapely.Polygon], np.random.Generator], np.ndarray]:
    """Lots fill in patches, and those at the edge of a town last, so that it thins outwards."""

    def ranks(quarter: Quarter, lots_: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        x, y = shapely.get_coordinates(shapely.centroid(lots_)).T
        inside = shapely.distance(shapely.points(x, y), quarter.area.boundary)
        edge = np.clip(1 - inside / EDGE_DEPTH, 0, 1)
        return even(1.6 * noise.share(x, y, PATCH, seed) + 0.9 * edge + 0.25 * rng.random(len(x)))

    return ranks


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1010, turns: tuple[int, ...] = TURNS, tube_turns: tuple[int, ...] = TUBE_TURNS,
          made: Callable[..., Building] | None = None) -> list[Building]:
    """The houses of the towns. `made` builds one from its style, lot and years where a city has houses of its own, else `house` does."""
    rng = np.random.default_rng(seed)
    entries = [_drawn(entry) for entry in geography["towns"]]
    styles = {entry["name"]: entry["style"] for entry in entries}
    found = _claimed(entries)
    out: list[Building] = []
    for i, quarter in enumerate(found):
        style = styles[quarter.name]

        def build(q: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, style: str = style) -> Building:
            if end >= q.years[-1] and q.shares[-1] > 0:
                # What stands at the end of the levels stays until a building of today takes its place.
                end = place.NOW
            return (made or house)(style, shape, start, end, rng)

        if style == "tube":
            out += _tubes(quarter, lanes(features, quarter.area), closed, rng, seed + i, tube_turns)
        else:
            out += laid_out([quarter], closed, geography["gardens"], build, turns=turns, rng=rng, lot=quarter.lot, block=max(2600.0, quarter.lot * 3),
                            lasts=LASTS, ranks=_ranks(seed + i))
    return burned(out, geography["fires"], np.random.default_rng(seed + 1))


def _drawn(entry: dict) -> dict:
    """A town written as a road `along` which it lies, `width` metres wide, as the strip of land it holds."""
    if "along" not in entry:
        return entry
    strip = place.line(entry["along"]).buffer(entry["width"] / 2, cap_style="flat")
    lon, lat = place.to_globe(*np.array(strip.exterior.coords).T)
    return {**entry, "area": np.column_stack([lat, lon]).tolist()}


def _claimed(entries: list[dict]) -> list[Quarter]:
    """The towns with their land. What two of them hold at the same time belongs to the first, but a town that came
    after another on the same ground has it all: Tống Bình's ground became the old quarter, and the Lê's imperial
    city the Nguyễn citadel."""
    out = []
    for i, entry in enumerate(entries):
        first, last = _lived(entry)
        earlier = [quarters([other])[0].area for other in entries[:i] if _lived(other)[0] < last and first < _lived(other)[1]]
        quarter = quarters([entry])[0]
        out.append(replace(quarter, area=quarter.area.difference(shapely.union_all(earlier))) if earlier else quarter)
    return out


def _lived(entry: dict) -> tuple[int, int]:
    """The years in which a town had houses."""
    years = [place.year(y) for y, share in entry["levels"] if share > 0]
    last = place.year(entry["levels"][-1][0])
    return min(years), last if entry["levels"][-1][1] == 0 else place.NOW


def lanes(features: list[Feature], area: BaseGeometry) -> list[shapely.LineString]:
    """Today's streets and lanes inside an area, which there follow the old ones."""
    shapely.prepare(area)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in LANES]
    return [part for line in lines if area.intersects(line) for part in shapely.get_parts(line.intersection(area.buffer(30))) if part.length > 15]


def _tubes(quarter: Quarter, streets: list[shapely.LineString], closed: BaseGeometry, rng: np.random.Generator, seed: int,
           turns: tuple[int, ...] = TUBE_TURNS, made: Callable[..., Building] | None = None) -> list[Building]:
    """Tube houses on the fronts of the blocks between the streets, a narrow lot for each, as many built on in each year as
    the quarter's share says. `made` builds one where a city has houses of its own."""
    ground = shapely.union_all([s.buffer(3.0, cap_style="flat", quad_segs=2) for s in streets])
    blocks = [b for b in place.polygons(quarter.area.difference(ground).difference(closed)) if b.area > 120]
    houses: list[tuple[shapely.Polygon, list[shapely.Polygon]]] = []
    for block in blocks:
        front = block.difference(block.buffer(-rng.uniform(*FRONT), join_style="mitre"))
        back = block.buffer(-BACK, join_style="mitre").difference(block.buffer(-DEEP, join_style="mitre"))
        inside = block.buffer(-REAR[0], join_style="mitre")
        rear = inside.difference(inside.buffer(-rng.uniform(*REAR[1]), join_style="mitre"))
        # The lots are cut along the edge of the block, a few metres in from the street.
        edges = [part.exterior for part in place.polygons(block.buffer(-1.5, join_style="mitre"))]
        spots = []
        for edge in edges:
            steps = np.cumsum(rng.uniform(*WIDE, int(edge.length / WIDE[0]) + 2))
            spots += [edge.interpolate(d).coords[0] for d in steps[steps < edge.length]]
        if len(spots) < 3:
            continue
        points = shapely.points(spots)
        for cell in shapely.get_parts(shapely.voronoi_polygons(shapely.multipoints(points), extend_to=block)):
            parts = [_largest(cell.intersection(part)) if not part.is_empty else None for part in (front, back, rear)]
            if parts[0] is not None:
                houses.append((parts[0], parts))
    if not houses:
        return []
    ranks = _ranks(seed)(quarter, [shape for shape, _ in houses], rng)
    out = []
    for (_, parts), rank in zip(houses, ranks.tolist(), strict=True):
        behind = [True, rng.random() < 0.45, rng.random() < REAR[2]]
        for start, end in quarter.spans(rank, rng):
            if end >= quarter.years[-1] and quarter.shares[-1] > 0:
                end = place.NOW
            # Rebuilt now and then until the quarter's last year; the house then standing stays as long as its span.
            last = min(end, int(quarter.years[-1]))
            while last - start >= 12:
                until = last if last - start < LASTS[1] else start + int(rng.integers(*LASTS))
                for turn in turns:
                    if start < turn - 30 < until:
                        until = turn + int(rng.integers(-25, 40))
                until = end if until >= last else until
                for k, shape in enumerate(parts):
                    if shape is not None and behind[k]:
                        out.append((made or house)("tube", shape, start + 3 * k, until, rng))
                start = until
    return out


def _placed(hall: shapely.Polygon, lot: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """A hall moved off the middle of its lot and turned a little, if it still fits, so that rows of lots do not show."""
    reach = 0.25 * (lot.area - hall.area) ** 0.5
    moved = shapely.affinity.rotate(shapely.affinity.translate(hall, *rng.uniform(-reach, reach, 2)), rng.normal(0, 6))
    return moved if lot.contains(moved) else hall


def _largest(shape: BaseGeometry) -> shapely.Polygon | None:
    parts = [p for p in place.polygons(shape) if p.area > 12]
    if not parts:
        return None
    return clean(max(parts, key=lambda p: p.area), 0.4)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "tube":
        if start < 1885:
            # Brick under tiles, one storey, and from the 18th century more often two.
            height = rng.uniform(5.8, 7.0) if start > 1700 and throw < 0.35 else rng.uniform(3.6, 4.6)
            return roofed(Building(shape, "courtyard", height, start, end, seed=seed), 0.5)
        # Shophouses of two or three storeys with plastered fronts.
        return roofed(Building(shape, "plastered", rng.uniform(6.6, 10.4), start, end, seed=seed), 0.42)
    if style == "court":
        # Halls and offices of the court under grey tiles, of brick or of dark wood, each placed a little differently in
        # its yard. The great halls under glazed tiles are landmarks.
        hall = courtyard(shape, 8) if throw < 0.1 else _placed(inner(shape, rng.uniform(0.22, 0.45), long=rng.uniform(1.4, 2.4)), shape, rng)
        kind = "jiin" if rng.random() < 0.4 else "siheyuan"
        return roofed(Building(hall, kind, rng.uniform(6, 9), start, end, seed=seed), 0.55)
    if style == "barracks":
        # Long halls of the garrison, of earth under grey tiles.
        return roofed(Building(_placed(inner(shape, rng.uniform(0.35, 0.5), long=3.0), shape, rng), "rammed", rng.uniform(4.5, 5.5), start, end, seed=seed), 0.6)
    if style == "stalls":
        # The stalls of a market under thatch, close together on beaten earth.
        return roofed(Building(inner(shape, 0.6, long=1.4), "kayabuki", rng.uniform(2.6, 3.2), start, end, seed=seed), 0.7)
    if style == "villa":
        # Houses of the French years under tiles, in gardens.
        return roofed(Building(inner(shape, 0.24, long=1.3), "villa", rng.choice([5.0, 7.8, 10.2]), start, end, seed=seed, paved=False), 0.6)
    if style == "garden" and throw < (0.12 if start < 1802 else 0.4 if start < 1900 else 0.7):
        # A garden house of Huế: a low timber hall under tiles.
        return roofed(Building(inner(shape, 0.24, long=1.8), "courtyard" if start < 1930 else "plastered", rng.uniform(3.4, 4.4), start, end, seed=seed, paved=False), 0.6)
    # Houses of wood under thatch, in their gardens.
    return roofed(Building(inner(shape, 0.28, long=1.8), "kayabuki", rng.uniform(3, 4), start, end, seed=seed, paved=False), 0.8)


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1420) -> tuple[list[Building], list[tuple[dict, BaseGeometry]], list[Lake]]:
    """Villages at the places that keep their names, strung along the nearest road or stream, each of its own size and
    shape, with a pond and a communal house. Brick and tiles took over from thatch from the 19th century."""
    rng = np.random.default_rng(seed)
    lines = [f for f in features if f.shape.geom_type == "LineString" and (f.tags.get("highway") in ROADS or f.tags.get("waterway") in STREAMS)]
    ways, streams = [place.plane(f.shape) for f in lines], [f.tags.get("waterway") in STREAMS for f in lines]
    tree = shapely.STRtree(ways)
    rings, found, ponds, halls = [], [], [], []
    for entry in geography["villages"]:
        at = shapely.Point(place.spot(entry["at"]))
        reach = entry["radius"] * float(np.exp(rng.normal(0, 0.3)))
        nearest = int(tree.nearest(at))
        ring = _village(at, reach, ways[nearest], streams[nearest], rng).difference(closed)
        if ring.is_empty:
            continue
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        shares = np.array([share for _, share in entry["levels"]], float)
        first = int(years[0])
        # The pond lies at the village's edge, before its communal house.
        x, y = shapely.get_coordinates(ring.centroid)[0]
        turn = rng.uniform(0, 2 * np.pi)
        r = (ring.area / np.pi) ** 0.5
        px, py = x + np.cos(turn) * r * 0.75, y + np.sin(turn) * r * 0.75
        size = r * rng.uniform(0.18, 0.3)
        pond = shapely.affinity.scale(shapely.Point(px, py).buffer(size, 10), rng.uniform(1.0, 1.7), 1.0)
        ponds.append(Lake(pond, first, place.NOW))
        hx, hy = x + np.cos(turn) * r * 0.4, y + np.sin(turn) * r * 0.4
        hall = place.rectangle(hx, hy, rng.uniform(14, 20), rng.uniform(8, 11), np.degrees(turn) % 360)
        halls.append(roofed(Building(shapely.geometry.polygon.orient(hall), "jiin", rng.uniform(4.5, 6), max(first, 1450), place.NOW, seed=int(rng.integers(1, 32000))), 0.7))
        rings.append((entry, ring))
        found.append(Quarter(entry["name"], ring.difference(pond.buffer(6)).difference(hall.buffer(5)), years, shares, 480))
    brick = place.spot([20.9796, 105.9146])

    def build(_: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if end >= 2000:
            end = place.NOW
        x, y = shapely.get_coordinates(shape.centroid)[0]
        tiled = 0.35 if start > 1850 else 0.08
        if np.hypot(x - brick[0], y - brick[1]) < 500 and start > 1450:
            # Bát Tràng's potters built in brick.
            tiled = 0.75
        if rng.random() < tiled:
            b = Building(inner(shape, 0.3, long=1.9), "courtyard", rng.uniform(3.8, 4.8), start, end, seed=int(rng.integers(1, 32000)), paved=False)
            return roofed(b, 0.5)
        return house("village", shape, start, end, rng)

    houses = laid_out(found, closed, [], build, turns=TURNS[3:], rng=rng, lot=480, block=2400, lasts=(220, 450))
    return [*houses, *halls], rings, ponds


def settled(old: list[Building], today: list[Building], rng: np.random.Generator) -> list[Building]:
    """Old houses that would stand until today where no building of today stands end some time after 1950: today's
    village houses are among today's buildings."""
    tree = shapely.STRtree([b.shape for b in today])
    hit = np.zeros(len(old), bool)
    found, _ = tree.query([b.shape for b in old], predicate="intersects")
    hit[found] = True
    for b, under in zip(old, hit.tolist(), strict=True):
        if b.end == place.NOW and not under and b.kind != "jiin":
            b.end = max(b.start + 4, int(rng.integers(1955, 2000)))
    return old


def streets(geography: dict, features: list[Feature], houses: list[Building], styles: tuple[str, ...] = ("tube",)) -> list[dict]:
    """The streets of the merchants' towns, each piece for the years in which houses stood beside it, until today's
    streets take over. In towns of the other `styles` only the longer streets with a name are old."""
    pieces = []
    for entry in geography["towns"]:
        if entry["style"] not in styles:
            continue
        for line in lanes(features if entry["style"] == "tube" else _named(features), place.area(entry["area"])):
            cuts = np.linspace(0, line.length, max(2, round(line.length / PIECE) + 1))
            pieces += [substring(line, a, b) for a, b in itertools.pairwise(cuts)]
    if not pieces:
        return []
    kinds = ("courtyard", "plastered") if styles == ("tube",) else ("courtyard", "plastered", "kayabuki", "jiin", "siheyuan", "villa", "rammed")
    early = [b for b in houses if b.start < STREETS_UNTIL and b.kind in kinds]
    first = min(b.start for b in early)
    years = np.arange(first, STREETS_UNTIL)
    starts = np.clip(np.array([b.start for b in early]) - first, 0, len(years))
    ends = np.clip(np.array([b.end for b in early]) - first, 0, len(years))
    zones = [line.buffer(16, cap_style="flat") for line in pieces]
    which, found = shapely.STRtree([b.shape for b in early]).query(zones, predicate="intersects")
    count = np.zeros((len(pieces), len(years) + 1), int)
    np.add.at(count, (which, starts[found]), 1)
    np.add.at(count, (which, ends[found]), -1)
    lived = np.cumsum(count, axis=1)[:, :-1] >= BESIDE
    groups: dict[tuple, list] = {}
    for line, on in zip(pieces, lived, strict=True):
        for start, end in _runs(_steady(on), years):
            groups.setdefault((start, end), []).append(line)
    out = []
    for (start, end), lines in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(lines))):
            out.append({"from": start, "to": end, "width": 5, "surface": "earth", "points": np.round(np.array(piece.coords), 1).tolist()})
    return out


def _named(features: list[Feature]) -> list[Feature]:
    """Streets with a name of their own, not the numbered lanes off them."""
    return [f for f in features if f.tags.get("name") and not f.tags["name"].lower().startswith(("kiệt", "ngõ", "hẻm", "kiet"))]


def reached(today: list[Building]) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
    """For places, the year from which today's houses stand within 40 metres, or NaN."""
    middles = np.array([b.shape.centroid.coords[0] for b in today])
    starts = np.array([b.start for b in today], float)
    tree = cKDTree(middles)

    def years(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        away, near = tree.query(np.column_stack([x, y]), k=5, distance_upper_bound=40)
        found = np.where(np.isfinite(away), starts[np.minimum(near, len(starts) - 1)], np.nan)
        if not found.size:
            return np.full(len(x), np.nan)
        with warnings.catch_warnings():
            # Places with no house of today within reach have no year.
            warnings.simplefilter("ignore", RuntimeWarning)
            return np.nanmedian(np.where(np.isfinite(away), found, np.nan), axis=1)

    return years

