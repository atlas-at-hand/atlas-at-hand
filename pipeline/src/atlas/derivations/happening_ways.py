"""The ways that the people of a happening take along the streets of their city, in the year in which it happens.

    uv run python -m atlas.derivations.happening_ways [id...] [--release dev]

A happening with `streets: true` tells where its people were and when. This finds how they walked between: the shortest
way along the streets that the 3D city shows in that year, and along the story's own `passages` for the yards and alleys
that the city lacks. Of most old cities the files hold houses but few streets. There people walk between the houses,
around walls and landmarks, over bridges, and along the streets that are known (`Ground`). It writes content/happenings/ways/<id>.json, which is committed, because a city takes minutes to
derive and its sources are not on every computer. Run it again after changing a track, a passage or the city's streets;
the check of the happenings names every stretch that has no way yet. It also lists who would have to run or creep.
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Iterable
from functools import cached_property

import numpy as np
import shapely
import shapely.ops
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra

from atlas import way as grid
from atlas.derivations.city import place
from atlas.derivations.city.standing import Standing
from atlas.derivations.happenings import CONTENT, DAY, Happening, date_of, everything, stretches, ways_of
from atlas.derivations.london.streets import CARRIAGEWAY, RULE
from atlas.paths import data_dir

At = tuple[float, float]
# Metres beyond the outermost places in which a way may run.
ROOM = 500
# How far the end of a street may lie from the next one and still meet it: its strip ends at the other's edge.
MEETS = 12
# Streets laid out by rule are guesses, so a real one is taken up to this many times the distance. They have a width of their own.
GUESSED, BY_RULE = 2.0, round(2 * RULE * CARRIAGEWAY, 1)
# Closer than this in metres people simply cross over.
CROSSING = 14
# Metres a minute that are a run, and that are too slow for a walk.
RUN, CREEP = 115, 25
# The same for riders and coaches at a gallop, and for tanks, by the type of their unit.
GALLOP, MOUNTED = 300, ("cavalry", "dragoons", "baggage", "armour")
# Kilometres of street to a square kilometre around a story's places from which the streets alone lead everywhere.
STREETS_LEAD = 10
# What a metre costs beside a metre of open ground: on a known street, close to a wall, through a landmark that stands
# open, through a house, a town wall or a closed landmark, and through water. Nothing is quite shut, since a story may
# begin in a house, and the files know no doors, gates or ferries.
STREET, BESIDE, YARD, HOUSE, WATER = 0.7, 1.5, 2.0, 60.0, 60.0
# The metres to a cell of the grid between houses, the metres that count as close to a wall, and the room around a
# stretch: so many metres, or this part of its length, since the next bridge may lie far off.
CELL, CLOSE, AROUND, ASIDE = 1.0, 1.5, 250, 0.4
# Metres in water that are more than a rounded bank.
WADES = 15


class Streets:
    """A net of streets, and the shortest ways along it."""

    def __init__(self, lines: Iterable[tuple[shapely.LineString, float]], alleys: Iterable[shapely.LineString] = ()):
        lines = [(line, cost) for line, cost in lines if line.length > 0]
        alleys = [(line, 1.0) for line in alleys]
        every = [*lines, *alleys]
        shapes = [line for line, _ in every]
        tree = shapely.STRtree(shapes)
        joints = []
        for i, line in enumerate(shapes):
            for end in (line.coords[0], line.coords[-1]):
                spot = shapely.Point(end)
                for j in tree.query(spot, predicate="dwithin", distance=MEETS):
                    if j != i and (gap := shapely.shortest_line(spot, shapes[j])).length > 0:
                        joints.append((gap, 1.0))
        every += joints
        parts = shapely.get_parts(shapely.union_all([line for line, _ in every], grid_size=0.05))
        costs = shapely.STRtree([line for line, _ in every])
        self.pieces: list[shapely.LineString] = []
        self.cost: list[float] = []
        for part in parts:
            if part.length == 0:
                continue
            middle = part.interpolate(0.5, normalized=True)
            near = costs.query(middle, predicate="dwithin", distance=0.2)
            self.pieces.append(part)
            self.cost.append(min((every[i][1] for i in near), default=1.0))
        self.nodes: dict[At, int] = {}
        ends = [(self._node(p.coords[0]), self._node(p.coords[-1])) for p in self.pieces]
        self.between: dict[tuple[int, int], int] = {}
        for i, (a, b) in enumerate(ends):
            for pair in ((a, b), (b, a)):
                if a != b and (pair not in self.between or self._weight(i) < self._weight(self.between[pair])):
                    self.between[pair] = i
        pairs = list(self.between)
        n = len(self.nodes)
        self.graph = sparse.csr_matrix(([self._weight(self.between[p]) for p in pairs], ([p[0] for p in pairs], [p[1] for p in pairs])), (n, n))
        # Only the net that holds together: a street of its own leads nowhere.
        _, part = sparse.csgraph.connected_components(self.graph, directed=False)
        main = np.bincount(part).argmax()
        self.usable = [i for i, (a, _) in enumerate(ends) if part[a] == main]
        self.ends = ends
        self.tree = shapely.STRtree([self.pieces[i] for i in self.usable])

    def _node(self, at: At) -> int:
        return self.nodes.setdefault((round(at[0], 2), round(at[1], 2)), len(self.nodes))

    def _weight(self, piece: int) -> float:
        return self.pieces[piece].length * self.cost[piece]

    def _on(self, at: At) -> tuple[int, float]:
        """The piece of street closest to a place, and how far along it."""
        spot = shapely.Point(at)
        piece = self.usable[int(self.tree.nearest(spot))]
        return piece, self.pieces[piece].project(spot)

    def way(self, a: At, b: At) -> list[At]:
        """The corners of the way from one place to another, without its two ends."""
        if math.dist(a, b) <= CROSSING:
            return []
        (first, along), (last, until) = self._on(a), self._on(b)
        if first == last:
            return _corners(a, _cut(self.pieces[first], along, until), b)
        starts = self.ends[first]
        ways, before = dijkstra(self.graph, indices=list(starts), return_predecessors=True)
        best = None
        for i, start in enumerate(starts):
            for k, end in enumerate(self.ends[last]):
                far = lambda piece, at, other: (at if other == 0 else self.pieces[piece].length - at) * self.cost[piece]
                total = far(first, along, i) + ways[i][end] + far(last, until, k)
                if best is None or total < best[0]:
                    best = total, i, k
        _, i, k = best
        nodes = [self.ends[last][k]]
        while nodes[-1] != starts[i]:
            nodes.append(int(before[i][nodes[-1]]))
        nodes.reverse()
        line = _cut(self.pieces[first], along, 0 if i == 0 else self.pieces[first].length)
        for x, y in zip(nodes, nodes[1:]):
            piece = self.between[x, y]
            coords = list(self.pieces[piece].coords)
            line += coords if self.ends[piece][0] == x else coords[::-1]
        line += _cut(self.pieces[last], 0 if k == 0 else self.pieces[last].length, until)
        return _corners(a, line, b)


class Ground:
    """The open ground between what stands in a city, and the easiest ways over it."""

    def __init__(self, city: Standing, passages: Iterable[shapely.LineString] = ()):
        self.city, self.passages = city, list(passages)

    @cached_property
    def _marks(self) -> tuple[list, list]:
        marks = self.city.landmarks()
        return [land for _, land, is_open in marks if is_open], [land for _, land, is_open in marks if not is_open]

    def costs(self, box: shapely.Polygon, cell: float) -> np.ndarray:
        """What a metre costs in each cell of a box, from its south-west."""
        west, south, east, north = box.bounds
        height, width = math.ceil((north - south) / cell), math.ceil((east - west) / cell)

        def drawn(shapes: Iterable, touched: bool = False) -> np.ndarray:
            shapes = [shape for shape in shapes if not shape.is_empty and shape.intersects(box)]
            if not shapes:
                return np.zeros((height, width), bool)
            return rasterize(shapes, (height, width), transform=Affine(cell, 0, west, 0, cell, south), all_touched=touched).astype(bool)

        yards, closed = self._marks
        streets = drawn(line.buffer(max(width / 2 - CLOSE, 1)) for line, width in self.city.streets())
        walls = drawn(line.buffer(width / 2) for line, width in self.city.lines("wall"))
        solid = drawn([*self.city.houses(box), *closed]) | walls
        x, y = np.meshgrid(west + (np.arange(width) + 0.5) * cell, south + (np.arange(height) + 0.5) * cell)
        cost = np.ones((height, width))
        cost[ndimage.distance_transform_edt(~solid) * cell <= CLOSE] = BESIDE
        cost[drawn(yards)] = YARD
        cost[streets] = STREET
        cost[self.city.wet(x, y)] = WATER
        cost[solid] = HOUSE
        # A street goes through a town wall by its gate, and a gate stands open.
        cost[walls & streets] = STREET
        cost[walls & drawn(land.buffer(3) for land in yards)] = YARD
        cost[drawn(line.buffer(max(width / 2, 2)) for line, width in self.city.lines("bridge"))] = STREET
        cost[drawn((line.buffer(1.5) for line in self.passages), touched=True)] = STREET
        return cost

    def wades(self, line: shapely.LineString) -> float:
        """The metres of a way that lie in water, beside the bridges and passages."""
        dry = shapely.union_all([bridge.buffer(max(width / 2, 2) + 3) for bridge, width in self.city.lines("bridge")] + [p.buffer(5) for p in self.passages])
        spots = shapely.get_coordinates(line.segmentize(2).difference(dry))
        return 2.0 * int(self.city.wet(*spots.T).sum()) if len(spots) else 0.0

    def way(self, a: At, b: At) -> list[At]:
        """The corners of the way from one place to another, without its two ends."""
        if math.dist(a, b) <= CROSSING:
            return []
        box = shapely.LineString([a, b]).envelope.buffer(max(AROUND, ASIDE * math.dist(a, b)), join_style="mitre").envelope
        cell = max(CELL, math.sqrt(box.area / grid.MOST))
        cost = self.costs(box, cell)
        west, south, *_ = box.bounds
        at = lambda spot: (min(int((spot[1] - south) / cell), cost.shape[0] - 1), min(int((spot[0] - west) / cell), cost.shape[1] - 1))
        cells = straightened(grid.cheapest(cost, np.zeros(len(cost)), 1, at(a), at(b)), cost)
        return _corners(a, [a, *((west + (c + 0.5) * cell, south + (r + 0.5) * cell) for r, c in cells[1:-1]), b], b)


def straightened(cells: list[tuple[int, int]], cost: np.ndarray) -> list[tuple[int, int]]:
    """The way without the corners that only the grid's few directions give it: straight wherever that costs no more."""
    corners = np.array(cells, dtype=float)
    prices = np.hypot(*np.diff(corners, axis=0).T) * (cost[tuple(np.array(cells[1:]).T)] + cost[tuple(np.array(cells[:-1]).T)]) / 2
    paid = np.concatenate([[0], np.cumsum(prices)])

    def straight(i: int, j: int) -> float:
        long = math.dist(cells[i], cells[j])
        line = np.linspace(corners[i], corners[j], int(2 * long) + 2).round().astype(int)
        return long * float(cost[line[:, 0], line[:, 1]].mean())

    out, i = [cells[0]], 0
    while i < len(cells) - 1:
        j = len(cells) - 1
        while j > i + 1 and straight(i, j) > paid[j] - paid[i] + 0.01:
            j = i + max(1, int((j - i) * 0.85))
        out.append(cells[j])
        i = j
    return out


def _cut(line: shapely.LineString, start: float, end: float) -> list[At]:
    piece = shapely.ops.substring(line, start, end)
    return list(piece.coords)


def _corners(a: At, line: list[At], b: At) -> list[At]:
    """A way without points that lie on a straight line or on each other."""
    kept = [line[0]]
    for point in line[1:]:
        if math.dist(point, kept[-1]) > 0.5:
            kept.append(point)
    if len(kept) > 2:
        kept = list(shapely.LineString(kept).simplify(0.8).coords)
    if len(kept) > 1:
        kept = kept[1:] if math.dist(a, kept[0]) < 1 else kept
        kept = kept[:-1] if len(kept) and math.dist(kept[-1], b) < 1 else kept
    return kept


def streets(one: Happening, release: str) -> Streets | Ground:
    """The streets of a happening's city around its places in its year, or the ground between its houses where few are known."""
    # The year in which the map shows the city, as 78 for Pompeii, whose houses end with it in 79.
    year = next((moment.city_year for moment in one.moments if moment.city_year is not None), date_of(one.start // DAY)[0])
    standing = Standing(data_dir() / "web" / release / one.city, year)
    spots = [place.spot([at[1], at[0]]) for a, b, _ in stretches(one) for at in (a, b)]
    around = shapely.box(*np.min(spots, axis=0) - ROOM, *np.max(spots, axis=0) + ROOM)
    passages = [place.line([(lat, lon) for lon, lat in p]) for p in one.passages]
    near = [(line, width) for line, width in standing.streets() if line.length > 0 and line.intersects(around)]
    if sum(line.length for line, _ in near) / 1000 < STREETS_LEAD * around.area / 1e6:
        return Ground(standing, passages)
    # Streets that are gone but known are drawn by hand, some as wide as those by rule.
    known = shapely.union_all([place.line(entry["points"]) for entry in place.content("geography").get("gone", [])]).buffer(2)
    return Streets([(line, GUESSED if width == BY_RULE and not known.contains(line) else 1.0) for line, width in near], passages)


def fastest(one: Happening, who: str) -> int:
    """Metres a minute that somebody of a story can keep up."""
    mounted = [unit.id for unit in one.units if unit.type in MOUNTED] + [person.id for person in one.people if person.mounted]
    return GALLOP if who in mounted else RUN


def found(one: Happening, release: str) -> tuple[dict[str, list], list[str]]:
    """The way of each stretch, and what to look at again: who would have to run or to creep."""
    with place.visit(next(city for city in place.CITIES if city.id == one.city)):
        net = streets(one, release)
        out, odd = {}, []
        for a, b, told in stretches(one):
            p, q = (place.spot([at[1], at[0]]) for at in (a, b))
            way = net.way(p, q)
            long = sum(math.dist(x, y) for x, y in zip([p, *way], [*way, q]))
            lon, lat = place.to_globe(*np.array(way).T) if way else ((), ())
            out[ways_of(a, b)] = [[round(float(x), 6), round(float(y), 6)] for x, y in zip(lon, lat)]
            if isinstance(net, Ground) and (wet := net.wades(shapely.LineString([p, *way, q]))) > WADES:
                odd.append(f"{told[0][0]} {told[0][2]}: {wet:.0f} m through water")
            for who, minutes, when in told:
                if long / minutes > fastest(one, who) or (long > 40 and long / minutes < CREEP):
                    odd.append(f"{who} {when}: {long:.0f} m in {minutes} min, {long / minutes:.0f} m/min")
    return out, odd


def main(arguments: list[str]) -> int:
    release = arguments[arguments.index("--release") + 1] if "--release" in arguments else "dev"
    names = [a for a in arguments if not a.startswith("--") and a != release]
    for one in everything()[0]:
        if not one.streets or (names and one.id not in names):
            continue
        ways, odd = found(one, release)
        folder = CONTENT / "ways"
        folder.mkdir(exist_ok=True)
        lines = ",\n".join(f"{json.dumps(key)}: {json.dumps(way, separators=(',', ':'))}" for key, way in sorted(ways.items()))
        (folder / f"{one.id}.json").write_text("{\n" + lines + "\n}\n")
        print("\n".join([*odd, f"{one.id}: {len(ways)} ways"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
