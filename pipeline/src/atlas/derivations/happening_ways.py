"""The ways that the people of a happening take along the streets of their city, in the year in which it happens.

    uv run python -m atlas.derivations.happening_ways [id...] [--release dev]

A happening with `streets: true` tells where its people were and when. This finds how they walked between: the shortest
way along the streets that the 3D city shows in that year, and along the story's own `passages` for the yards and alleys
that the city lacks. It writes content/happenings/ways/<id>.json, which is committed, because a city takes minutes to
derive and its sources are not on every computer. Run it again after changing a track, a passage or the city's streets;
the check of the happenings names every stretch that has no way yet. It also lists who would have to run or creep.
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Iterable
from functools import cache

import numpy as np
import shapely
import shapely.ops
from scipy import sparse
from scipy.sparse.csgraph import dijkstra

from atlas.derivations.city import place
from atlas.derivations.happenings import CONTENT, Happening, date_of, everything, stretches, ways_of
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


@cache
def _index(city: str, release: str) -> dict:
    return json.loads((data_dir() / "web" / release / city / "index.json").read_text())


def streets(one: Happening, release: str) -> Streets:
    """The net of a happening's city, around its places and in its year."""
    year = date_of(one.start // 1440)[0]
    spots = [place.spot([at[1], at[0]]) for a, b, _ in stretches(one) for at in (a, b)]
    around = shapely.box(*np.min(spots, axis=0) - ROOM, *np.max(spots, axis=0) + ROOM)
    # Streets that are gone but known are drawn by hand, some as wide as those by rule.
    known = shapely.union_all([place.line(entry["points"]) for entry in place.content("geography").get("gone", [])]).buffer(2)
    guess = lambda way, line: way["width"] == BY_RULE and not known.contains(line)
    lines = [(line := shapely.LineString(way["points"]), GUESSED if guess(way, line) else 1.0)
             for way in _index(one.city, release)["ways"] if way["from"] <= year < way["to"] and way["surface"] != "rail"]
    return Streets([(line, cost) for line, cost in lines if line.intersects(around)], [place.line([(lat, lon) for lon, lat in p]) for p in one.passages])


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
            for who, minutes, when in told:
                if long / minutes > RUN or (long > 40 and long / minutes < CREEP):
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
