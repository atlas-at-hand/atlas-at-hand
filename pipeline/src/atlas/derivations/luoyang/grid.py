"""The plans of the Sui and Tang city and of the Northern Wei wards, laid out from published sizes.

The Sui built the eastern capital in 605 and 606 astride the Luo. Digs measured its outer walls at about 7,290 metres
on the south, 7,312 on the east and 6,138 on the north. The Palace City and the Imperial City lay in the north-west
corner, north of the river, and the wards of a li a side filled the rest, 103 of them at most. The atlas lays the
plan out along the south wall and the line from Dingding Gate to the Yingtian Gate, which run 6.4 degrees anticlockwise
from east and north (`tang` in content/luoyang/geography.yaml). The streets through the gates are placed where the
gates were dug up or where the article puts them, and the wards are spaced evenly between, so one can be wrong by a
hundred metres or more.

The Northern Wei laid out wards of 300 paces a side around the walled city of the Han and Wei after 493. Yang Xuanzhi
names many of them but where most lay is not known, so the atlas spaces them evenly in the suburbs he describes
(`wei`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.xian import grid as xian_grid
from atlas.derivations.xian.grid import LANE, WARD_WALL

# The street of Dingding Gate, the streets of the gates and the others, and those along the inside of the walls.
DINGDING, GATES, BETWEEN, ALONG = 121.0, 60.0, 41.0, 20.0
# The outer walls in metres along the south wall (u) and the axis (v) from Dingding Gate.
WEST, EAST, NORTH = -2230.0, 5060.0, 7312.0
# The west wall north of the river is that of the Imperial City.
IMPERIAL = (-1050.0, 1050.0, 4350.0, 6700.0)
PALACE = (-700.0, 700.0, 4920.0, 6000.0)
# Yaoyi and Yuanbi, the small walled courts north of the Palace City.
NORTH_COURTS = (-700.0, 700.0, 6000.0, 6700.0)
# The Eastern City east of the Imperial City, and the Hanjia Granary north of it.
EASTERN = (1050.0, 1700.0, 4900.0, 6600.0)
GRANARY = (1050.0, 1700.0, 6600.0, NORTH)
# The streets from north to south south of the river, with their widths: through Houzai and Changxia Gates, and between.
SOUTH_COLUMNS = ((-1765.0, BETWEEN), (-1300.0, GATES), (-650.0, BETWEEN), (0.0, DINGDING), (615.0, BETWEEN), (1230.0, BETWEEN),
                 (1845.0, BETWEEN), (2460.0, GATES), (3110.0, BETWEEN), (3760.0, BETWEEN), (4410.0, BETWEEN))
# The streets from west to east south of the river; those through Yongtong and Jianchun Gates are wider.
SOUTH_ROWS = ((540.0, BETWEEN), (1080.0, GATES), (1620.0, BETWEEN), (2160.0, GATES), (2700.0, BETWEEN), (3240.0, BETWEEN), (3780.0, BETWEEN),
              (4320.0, BETWEEN), (4860.0, BETWEEN))
# North of the river: the streets from north to south, through Hui'an and Anxi Gates, and from west to east, through Shangdong Gate.
NORTH_COLUMNS = ((1700.0, BETWEEN), (2300.0, GATES), (2860.0, BETWEEN), (3420.0, GATES), (3980.0, BETWEEN), (4520.0, BETWEEN))
NORTH_ROWS = ((3230.0, BETWEEN), (3740.0, BETWEEN), (4250.0, BETWEEN), (4760.0, BETWEEN), (5270.0, BETWEEN), (5780.0, GATES), (6290.0, BETWEEN), (6800.0, BETWEEN))
# The markets: the South Market in two wards by the river, the North Market by the Caoqu canal, and the West Market.
MARKETS = (("South Market", (2460.0, 3760.0, 2700.0, 3240.0)), ("North Market", (2860.0, 3420.0, 5270.0, 5780.0)),
           ("West Market", (WEST, -1765.0, 540.0, 1080.0)))
# Wards of the Northern Wei: 300 paces of about 1.5 metres, with streets between. Their suburbs in metres east and north
# of the south-west corner of the walled city: west to the Zhangfang gully, east as far as the map reaches, and south of
# the Luo along the imperial road, where the lodges of the foreigners lay.
WEI_WARD, WEI_STREET = 470.0, 30.0
WEI_SUBURBS = ((-3600.0, -350.0, 300.0, 4300.0), (2950.0, 5900.0, 300.0, 4300.0), (-200.0, 2700.0, -3300.0, -2050.0))
# The Great Market, four li west of the Xiyang Gate and south of the road, eight li around.
WEI_MARKET = (-2400.0, -1500.0, 700.0, 1600.0)
# The smallest piece of a ward that the river or a palace leaves, in square metres.
SMALLEST = 40_000.0


@dataclass
class Ward(xian_grid.Ward):
    """A ward turned with its plan: its lanes run along the plan's axes, as a cross through its four gates."""

    turn: float = 0.0
    pivot: tuple[float, float] = field(default=(0.0, 0.0))

    def lane_lines(self) -> BaseGeometry:
        flat = affinity.rotate(self.shape, -self.turn, origin=self.pivot)
        x0, y0, x1, y1 = flat.bounds
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if self.kind == "market":
            across = [shapely.LineString([(x0, y0 + (y1 - y0) * t), (x1, y0 + (y1 - y0) * t)]) for t in (0.33, 0.67)]
            across += [shapely.LineString([(x0 + (x1 - x0) * t, y0), (x0 + (x1 - x0) * t, y1)]) for t in (0.33, 0.67)]
        else:
            across = [shapely.LineString([(x0, my), (x1, my)]), shapely.LineString([(mx, y0), (mx, y1)])]
        return affinity.rotate(shapely.MultiLineString(across), self.turn, origin=self.pivot)


@dataclass
class Plan:
    """The Sui and Tang city on the plane."""

    wards: list[Ward]
    streets: list[tuple[shapely.LineString, float]]
    outer: shapely.Polygon
    palace: shapely.Polygon
    imperial: shapely.Polygon
    courts: shapely.Polygon
    eastern: shapely.Polygon
    granary: shapely.Polygon
    # The way along the axis through the Palace City, without halls on it.
    axis: shapely.Polygon


class Frame:
    """Metres along a plan's axes from its origin, to the plane."""

    def __init__(self, origin: list[float], turn: float) -> None:
        self.x, self.y = place.spot(origin)
        self.turn = turn
        a = np.radians(turn)
        self.matrix = [np.cos(a), -np.sin(a), np.sin(a), np.cos(a), self.x, self.y]

    def put(self, shape: BaseGeometry) -> BaseGeometry:
        return affinity.affine_transform(shape, self.matrix)

    def box(self, u0: float, u1: float, v0: float, v1: float) -> shapely.Polygon:
        return self.put(shapely.box(min(u0, u1), min(v0, v1), max(u0, u1), max(v0, v1)))

    def line(self, *points: tuple[float, float]) -> shapely.LineString:
        return self.put(shapely.LineString(points))


def _cells(edges: list[tuple[float, float]], low: float, high: float) -> list[tuple[float, float]]:
    """The spans between streets at `edges`, each (middle, width), from `low` to `high` with a street along each end."""
    out, near = [], low + ALONG
    for middle, width in edges:
        if middle - width / 2 > near:
            out.append((near, middle - width / 2))
        near = middle + width / 2
    if high - ALONG > near:
        out.append((near, high - ALONG))
    return out


def tang(geography: dict, river: BaseGeometry) -> Plan:
    """The Sui and Tang city: its wards and markets outside the river of its time, its streets, walls and palaces."""
    frame = Frame(geography["tang"]["origin"], geography["tang"]["turn"])
    pivot = (frame.x, frame.y)
    imperial, palace, courts = frame.box(*IMPERIAL), frame.box(*PALACE), frame.box(*NORTH_COURTS)
    eastern, granary = frame.box(*EASTERN), frame.box(*GRANARY)
    outer = frame.put(shapely.Polygon([(WEST, 0), (EAST, 0), (EAST, NORTH), (IMPERIAL[0], NORTH), (IMPERIAL[0], 3600), (WEST, 3600)]))
    keep_out = shapely.union_all([river.buffer(25), imperial, eastern, granary, courts])
    # The wards south of the river, and those north of it.
    sides = place.polygons(outer.difference(river.buffer(25)))
    gate = frame.put(shapely.Point(0, 100))
    south = max((p for p in sides if p.contains(gate)), key=lambda p: p.area)
    north = shapely.union_all([p for p in sides if not p.equals(south)])
    wards: list[Ward] = []
    markets = {name: frame.box(*box) for name, box in MARKETS}
    taken = shapely.union_all(list(markets.values())).buffer(20, join_style="mitre")

    def add(name: str, shape: BaseGeometry, column: int, row: int, kind: str = "ward") -> None:
        shape = shape.intersection(south if row < 0 else north).difference(keep_out)
        if shape.is_empty:
            return
        part = max(place.polygons(shape), key=lambda p: p.area)
        if part.area > SMALLEST:
            wards.append(Ward(name, part, column, row, kind, frame.turn, pivot))

    for c, (u0, u1) in enumerate(_cells(list(SOUTH_COLUMNS), WEST, EAST)):
        for r, (v0, v1) in enumerate(_cells(list(SOUTH_ROWS), 0.0, 5400.0)):
            box = frame.box(u0, u1, v0, v1)
            if box.intersection(taken).area < box.area * 0.5:
                add(f"south {c} {r}", box.difference(taken), c, -r - 1)
    for c, (u0, u1) in enumerate(_cells(list(NORTH_COLUMNS), EASTERN[0], EAST)):
        for r, (v0, v1) in enumerate(_cells(list(NORTH_ROWS), 2700.0, NORTH)):
            box = frame.box(u0, u1, v0, v1)
            if box.intersection(taken).area < box.area * 0.5:
                add(f"north {c} {r}", box.difference(taken), c, r + 1)
    for name, box in markets.items():
        add(name, box.buffer(-10, join_style="mitre"), 3, -1 if box.intersects(south) and box.intersection(south).area > box.area / 2 else 1, "market")
    streets = []
    for u, width in SOUTH_COLUMNS:
        streets.append((frame.line((u, ALONG / 2), (u, 5400.0)).intersection(south.buffer(30)), width))
    for v, width in SOUTH_ROWS:
        streets.append((frame.line((WEST + ALONG / 2, v), (EAST - ALONG / 2, v)).intersection(south.buffer(30)), width))
    for u, width in NORTH_COLUMNS:
        streets.append((frame.line((u, 2700.0), (u, NORTH - ALONG / 2)).intersection(north.buffer(30)), width))
    for v, width in NORTH_ROWS:
        streets.append((frame.line((EASTERN[0] if v < EASTERN[2] else EASTERN[1], v), (EAST - ALONG / 2, v)).intersection(north.buffer(30)), width))
    # Along the inside of the outer walls.
    for line in (frame.line((WEST + ALONG / 2, ALONG / 2), (EAST - ALONG / 2, ALONG / 2)), frame.line((EAST - ALONG / 2, ALONG / 2), (EAST - ALONG / 2, NORTH - ALONG / 2)),
                 frame.line((EASTERN[1], NORTH - ALONG / 2), (EAST - ALONG / 2, NORTH - ALONG / 2)), frame.line((WEST + ALONG / 2, ALONG / 2), (WEST + ALONG / 2, 3600))):
        streets.append((line, ALONG))
    # No street runs through a market, a palace or the river.
    closed = shapely.union_all([taken.buffer(-15), imperial, eastern, granary, courts, river.buffer(10)])
    streets = [(part, width) for line, width in streets for part in shapely.get_parts(line.difference(closed)) if part.geom_type == "LineString" and part.length > 50]
    return Plan(wards, streets, outer, palace, imperial.difference(palace), courts, eastern, granary, frame.box(-70, 70, PALACE[2] - 10, NORTH_COURTS[3]))


def wei(geography: dict, river: BaseGeometry, keep_out: BaseGeometry) -> tuple[list[Ward], list[tuple[shapely.LineString, float]]]:
    """The wards of the Northern Wei outside the walled city and the river, and the streets between them."""
    frame = Frame(geography["wei"]["origin"], 0.0)
    pitch = WEI_WARD + WEI_STREET
    market = frame.box(*WEI_MARKET)
    closed = shapely.union_all([river.buffer(30), keep_out, market.buffer(WEI_STREET)])
    edge = shapely.box(-place.HALF * 0.97, -place.HALF * 0.97, place.HALF * 0.97, place.HALF * 0.97)
    wards, streets = [], []
    for s, (u0, u1, v0, v1) in enumerate(WEI_SUBURBS):
        columns, rows = int((u1 - u0) // pitch), int((v1 - v0) // pitch)
        for c in range(columns):
            for r in range(rows):
                a, b = u0 + c * pitch + WEI_STREET / 2, v0 + r * pitch + WEI_STREET / 2
                shape = frame.box(a, a + WEI_WARD, b, b + WEI_WARD).intersection(edge).difference(closed)
                if shape.is_empty:
                    continue
                part = max(place.polygons(shape), key=lambda p: p.area)
                if part.area > SMALLEST * 0.6:
                    wards.append(Ward(f"wei {s} {c} {r}", part, c + 2, r + 1))
        for c in range(columns + 1):
            streets.append((frame.line((u0 + c * pitch, v0), (u0 + c * pitch, v0 + rows * pitch)), WEI_STREET))
        for r in range(rows + 1):
            streets.append((frame.line((u0, v0 + r * pitch), (u0 + columns * pitch, v0 + r * pitch)), WEI_STREET))
    wards.append(Ward("Great Market", market.buffer(-10, join_style="mitre"), 3, 0, "market"))
    cut = shapely.union_all([river.buffer(10), keep_out, market.buffer(-5)])
    streets = [(part, width) for line, width in streets for part in shapely.get_parts(line.intersection(edge).difference(cut)) if part.geom_type == "LineString" and part.length > 50]
    return wards, streets


def lanes_of(ward: Ward) -> list[shapely.LineString]:
    """The middle lines of a ward's lanes, inside its walls."""
    inner = ward.shape.buffer(-WARD_WALL[0])
    return [p for p in shapely.get_parts(ward.lane_lines().intersection(inner)) if p.length > 20]


__all__ = ["LANE", "WARD_WALL", "Frame", "Plan", "Ward", "lanes_of", "tang", "wei"]
