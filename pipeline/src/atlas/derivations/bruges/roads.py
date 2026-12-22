"""The streets of the old town and the roads to the villages, on today's lines.

Most streets inside the second wall are medieval, so each of today's shows from the year the town reached it, unless
geography.yaml names it among those cut later (`cut`). A road of the country is the shortest way between its places
along today's roads, without the motorways and the large roads of the 20th century. No source gives its old course.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
import shapely.ops
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.lots import Growth
from atlas.importers.osm import Feature

STREETS = {"primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "pedestrian"}
# What a metre of each kind of road counts for in the search for the old way. The long straight ones came late.
COST = {"primary": 1.0, "secondary": 1.0, "tertiary": 1.0, "unclassified": 1.0, "residential": 1.1, "living_street": 1.1, "pedestrian": 1.1, "service": 1.6,
        "track": 1.5, "footway": 1.6, "path": 1.8, "cycleway": 1.5}
# Two pieces of one street that lie closer than this are its two sides.
SIDES = 17.0


def single(pieces: list[BaseGeometry], apart: float = SIDES, shortest: float = 14.0) -> list[shapely.LineString]:
    """The pieces without those that run beside a longer one, as the second carriageway of a road does."""
    out: list[shapely.LineString] = []
    for piece in sorted(pieces, key=lambda p: -p.length):
        near = [o for o in out if o.distance(piece) < apart]
        rest = piece.difference(shapely.union_all(near).buffer(apart, cap_style="flat")) if near else piece
        if near and rest.length < piece.length * 0.6:
            out += [p for p in shapely.get_parts(rest) if p.length > max(shortest, 3 * apart)]
        else:
            out.append(piece)
    return out


def town(features: list[Feature], geography: dict) -> list[dict]:
    """Every street of the old town, each piece from the year the town reached it."""
    growth = Growth(geography["growth"], np.random.default_rng(7), before=40)
    old = place.area(geography["growth"][5]["areas"][0])
    cut = {name: entry["from"] for entry in geography["cut"] for name in entry["names"]}
    pieces: dict[tuple, list] = {}
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in STREETS or f.tags.get("tunnel"):
            continue
        shape, name = place.plane(f.shape), f.tags.get("name", "")
        middle = shape.interpolate(0.5, normalized=True)
        if old.contains(middle):
            pieces.setdefault((cut.get(name) or growth.year(middle) or 1300, name), []).append(shape)
    out = []
    for (year, _), found in sorted(pieces.items(), key=lambda row: row[0]):
        merged = shapely.get_parts(shapely.line_merge(shapely.union_all(found)))
        for line in single(list(merged), apart=9.0, shortest=8.0):
            out.append({"from": year, "to": "now", "width": 4.6, "surface": "earth" if year < 1250 else "stone", "points": _points(line)})
            if year < 1250:
                out[-1]["to"] = 1250
                out.append({**out[-1], "from": 1250, "to": "now", "surface": "stone"})
    return out


@dataclass
class Net:
    nodes: np.ndarray
    links: csr_matrix
    tree: cKDTree

    @staticmethod
    def of(features: list[Feature]) -> Net:
        number: dict[tuple[float, float], int] = {}
        a, b, cost = [], [], []
        for f in features:
            weight = COST.get(f.tags.get("highway", ""))
            if weight is None or f.shape.geom_type != "LineString":
                continue
            points = np.round(shapely.get_coordinates(place.plane(f.shape)), 1)
            row = [number.setdefault((x, y), len(number)) for x, y in points.tolist()]
            a += row[:-1]
            b += row[1:]
            cost += (np.hypot(*np.diff(points, axis=0).T) * weight + 0.01).tolist()
        nodes = np.array(list(number))
        links = csr_matrix((cost + cost, (a + b, b + a)), shape=(len(nodes), len(nodes)))
        return Net(nodes, links, cKDTree(nodes))

    def way(self, places: list[tuple[float, float]]) -> shapely.LineString:
        _, stops = self.tree.query(np.array(places))
        out: list[int] = []
        for a, b in zip(stops[:-1].tolist(), stops[1:].tolist(), strict=True):
            _, before = dijkstra(self.links, indices=a, return_predecessors=True)
            row = [b]
            while row[-1] != a:
                if (last := int(before[row[-1]])) < 0:
                    raise ValueError(f"no road between {place.to_globe(*self.nodes[a])} and {place.to_globe(*self.nodes[b])}")
                row.append(last)
            out += row[::-1] if not out else row[::-1][1:]
        return shapely.LineString(self.nodes[out])


def country(features: list[Feature], geography: dict) -> list[dict]:
    """The roads of `roads`, each along today's from place to place, and once where several share a stretch."""
    net, out, drawn = Net.of(features), [], []
    old = place.area(geography["growth"][5]["areas"][0])
    # The oldest first: a later road begins where it leaves an older one.
    for entry in sorted(geography["roads"], key=lambda e: place.year(e["from"])):
        line = net.way([place.spot(p) for p in entry["via"]]).simplify(2.0)
        rest = line.difference(shapely.union_all(drawn).buffer(SIDES)) if drawn else line
        if place.year(entry["from"]) >= 1000:
            rest = rest.difference(old)
        drawn.append(line)
        for piece in shapely.get_parts(rest):
            if piece.length > 40:
                # Reach back to the road it leaves.
                out.append({"from": entry["from"], "to": "now", "width": entry["width"], "surface": "earth", "points": _points(_joined(piece, line))})
    return out


def _joined(piece: shapely.LineString, line: shapely.LineString) -> shapely.LineString:
    a, b = sorted(line.project(shapely.Point(p)) for p in (piece.coords[0], piece.coords[-1]))
    return shapely.ops.substring(line, max(a - SIDES - 1, 0), min(b + SIDES + 1, line.length))


def _points(line: shapely.LineString) -> list[list[float]]:
    lon, lat = place.to_globe(*np.array(line.simplify(1.0).coords).T)
    return np.column_stack([lat, lon]).tolist()
