"""The plan of Sui Daxing and Tang Chang'an: its walls, streets, wards and markets, laid out from published sizes.

The survey of 1957 to 1962 measured the outer wall at 9,721 by 8,651.7 metres, with 11 streets from north to south and
14 from west to east. Most of the plan is gone, so the atlas places it by what can be seen today: the line of Zhuque
Street, the south wall of the Imperial City under the Ming wall, the west wall and the stretch at Mingde Gate kept as
parks, and the south wall of the Daming Palace, which was the city's north wall (`tang` in content/xian/geography.yaml).
Between them the wards and streets are spaced evenly within the published ranges, so a single ward can be wrong by a
hundred metres or more.
"""

from __future__ import annotations

from dataclasses import dataclass

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place

# Half the width of Zhuque Street, and the widths of the other streets: the one south of the Imperial City between
# Chunming and Jinguang Gates, the broad square between the Palace City and the Imperial City, the streets between the
# wards, and those along the inside of the walls.
ZHUQUE, CHUNMING, SQUARE, BETWEEN, ALONG = 75.0, 120.0, 220.0, 55.0, 25.0
# The Palace City and the Imperial City are 2,820 metres wide, and the Imperial City 1,844 deep with the square.
PALACE_HALF, IMPERIAL = 1410.0, 1844.0
# The streets from north to south between the wards, as distances from the axis on each side, with their widths: the
# streets of the gates of Anhua and Qixia, those along the Imperial City, and two through the outer wards.
INNER = ((735.0, 100.0), (1440.0, 60.0))
OUTER_STREETS = 2
# Rows of wards: nine south of the Imperial City, four beside it.
SOUTH_ROWS, NORTH_ROWS = 9, 4
# The streets across a ward: one in the narrow wards by the axis, a cross in the others, and four in a market.
LANE = 15.0
# The walls of the wards, of rammed earth.
WARD_WALL = (2.5, 3.0)


@dataclass
class Ward:
    """A ward of the city, a market or a palace: its ground inside its walls, and where it lies in the plan."""

    name: str
    shape: shapely.Polygon
    # 0 next to Zhuque Street, 4 by the outer wall; negative to the west.
    column: int
    # From 0 at the street south of the Imperial City: negative to the south, positive beside the Imperial City.
    row: int
    kind: str = "ward"

    def lane_lines(self) -> BaseGeometry:
        """The middle lines of the streets inside the ward, through its gates."""
        x0, y0, x1, y1 = self.shape.bounds
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        across = [shapely.LineString([(x0, my), (x1, my)])]
        if self.kind == "market":
            across = [shapely.LineString([(x0, y0 + (y1 - y0) * t), (x1, y0 + (y1 - y0) * t)]) for t in (0.33, 0.67)]
            across += [shapely.LineString([(x0 + (x1 - x0) * t, y0), (x0 + (x1 - x0) * t, y1)]) for t in (0.33, 0.67)]
        elif abs(self.column) > 1 or self.row > 0:
            across.append(shapely.LineString([(mx, y0), (mx, y1)]))
        return shapely.MultiLineString(across)

    @property
    def lanes(self) -> BaseGeometry:
        """The ground of the streets inside the ward."""
        return shapely.union_all([line.buffer(LANE / 2, cap_style="flat") for line in shapely.get_parts(self.lane_lines())])


@dataclass
class Plan:
    wards: list[Ward]
    # Each street with its width, as lines on the plane.
    streets: list[tuple[shapely.LineString, float]]
    outer: shapely.Polygon
    palace: shapely.Polygon
    imperial: shapely.Polygon


def plan(tang: dict) -> Plan:
    """The city's plan on the plane, from the places in the geography."""
    ax, ay = place.spot([tang["edge"], tang["axis"]])
    west, east = place.spot([tang["edge"], tang["west"]])[0] - ax, place.spot([tang["edge"], tang["east"]])[0] - ax
    south, north = place.spot([tang["south"], tang["axis"]])[1] - ay, place.spot([tang["north"], tang["axis"]])[1] - ay

    def at(x: float, y: float) -> tuple[float, float]:
        return ax + x, ay + y

    def box(x0: float, y0: float, x1: float, y1: float) -> shapely.Polygon:
        return shapely.box(*at(min(x0, x1), min(y0, y1)), *at(max(x0, x1), max(y0, y1)))

    # Columns on each side: two by the axis, three outer ones filling the rest to the wall.
    def columns(edge: float) -> list[tuple[float, float, float]]:
        """(near, far, width of the street beyond) for each column, from the axis outwards."""
        side = abs(edge)
        out, near = [], ZHUQUE
        for centre, width in INNER:
            out.append((near, centre - width / 2, width))
            near = centre + width / 2
        wide = (side - ALONG - near - OUTER_STREETS * BETWEEN) / (OUTER_STREETS + 1)
        for i in range(OUTER_STREETS + 1):
            far = near + wide
            out.append((near, far, BETWEEN if i < OUTER_STREETS else ALONG))
            near = far + BETWEEN
        return out

    def rows(depth: float, count: int, first: float, last: float) -> list[tuple[float, float]]:
        tall = (depth - first - last - (count - 1) * BETWEEN) / count
        return [(first + i * (tall + BETWEEN), first + i * (tall + BETWEEN) + tall) for i in range(count)]

    south_rows = rows(-south, SOUTH_ROWS, CHUNMING / 2, ALONG)
    north_rows = rows(north, NORTH_ROWS, CHUNMING / 2, ALONG)
    wards, streets = [], []
    for sign, edge in ((-1, west), (1, east)):
        cols = columns(edge)
        for c, (near, far, _) in enumerate(cols):
            for r, (top, bottom) in enumerate(south_rows):
                wards.append(Ward(f"{'west' if sign < 0 else 'east'} {c} {-r - 1}", box(sign * near, -top, sign * far, -bottom), sign * c, -r - 1))
            if c >= len(INNER):
                for r, (low, high) in enumerate(north_rows):
                    wards.append(Ward(f"{'west' if sign < 0 else 'east'} {c} {r + 1}", box(sign * near, low, sign * far, high), sign * c, r + 1))
        # The streets from north to south, and those along the walls.
        for near, far, width in cols:
            x = sign * (far + width / 2)
            top = north if far >= PALACE_HALF - 1 else -CHUNMING / 2
            streets.append((shapely.LineString([at(x, south + ALONG / 2), at(x, top - ALONG / 2)]), width))
    # The markets each take two wards of the fourth column, south of the street of Chunming Gate.
    for sign, name in ((-1, "West Market"), (1, "East Market")):
        pair = [w for w in wards if w.column == sign * 3 and w.row in (-1, -2)]
        joined = shapely.union_all([w.shape for w in pair]).envelope
        wards = [w for w in wards if w not in pair]
        wards.append(Ward(name, joined.buffer(-25, join_style="mitre"), sign * 3, -1, "market"))
    # Streets from west to east.
    for top, bottom in south_rows:
        y = -(bottom + BETWEEN / 2) if bottom < -south - ALONG - 1 else -(bottom + ALONG / 2)
        streets.append((shapely.LineString([at(west + ALONG / 2, y), at(east - ALONG / 2, y)]), BETWEEN if bottom < -south - ALONG - 1 else ALONG))
    streets.append((shapely.LineString([at(west + ALONG / 2, 0), at(east - ALONG / 2, 0)]), CHUNMING))
    for low, high in north_rows:
        y = high + (BETWEEN if high < north - ALONG - 1 else ALONG) / 2
        for sign, edge in ((-1, west), (1, east)):
            streets.append((shapely.LineString([at(sign * (PALACE_HALF + 30), y), at(edge - sign * ALONG / 2, y)]), BETWEEN if high < north - ALONG - 1 else ALONG))
    streets.append((shapely.LineString([at(0, south + ALONG / 2), at(0, -CHUNMING / 2)]), 2 * ZHUQUE))
    # No street runs through a market.
    markets = shapely.union_all([w.shape for w in wards if w.kind == "market"]).buffer(30, join_style="mitre")
    streets = [(part, width) for line, width in streets for part in shapely.get_parts(line.difference(markets)) if part.length > 50]
    outer = box(west, south, east, north)
    imperial = box(-PALACE_HALF, CHUNMING / 2, PALACE_HALF, IMPERIAL - SQUARE)
    palace = box(-PALACE_HALF, IMPERIAL, PALACE_HALF, north)
    return Plan(wards, streets, outer, palace, imperial)
