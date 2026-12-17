"""The plan of Heijō-kyō: its avenues, lanes and blocks.

The avenues lay 1,800 shaku apart, about 532.5 m between their middle lines, and lanes cut each square between them
(a bō) into 16 blocks (tsubo) about 133 m apart. The city was 9 jō from north to south and 4 bō on either side of the
Suzaku avenue. The outer capital (Gekyō) added 3 bō on the east from the second to the fifth jō, and the northern
extension (Hokuhenbō) two rows of blocks north of the first jō on the west, here beside the second to fourth bō. The plan is placed
on the rebuilt Suzakumon, which stands on the old axis, and turned 0.46 degrees west of north, as the axis runs from it
to the rebuilt Daigokuden. Today's streets that follow the old lines, such as Sanjō-dōri on the line of the Sanjō
avenue, fit it to within about 20 m.

Rows of blocks count from 0 in the north (the palace's two jō are rows 0 to 7) to 35 in the south, and columns from 0
beside the Suzaku avenue to 15 at the edge, on the east (Sakyō) or the west (Ukyō). The outer capital is columns 16 to
27 on the east, in rows 4 to 19, and the northern extension rows -2 and -1 on the west, in columns 4 to 15.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place

BO = 532.5
TSUBO = BO / 4
# Where the middle lines of the Suzaku and Nijō avenues cross, in metres on the city's plane, and the axis's turn.
SUZAKUMON = (34.68694, 135.79427)
NIJO_SOUTH = 35.0
TURN = -0.46
JO, BOS = 9, 4
# The outer capital's columns and rows, and the northern extension's.
OUTER, OUTER_ROWS = (16, 27), (4, 19)
NORTHERN, NORTHERN_COLUMNS = (-2, -1), (4, 15)
FIRST_ROW, LAST_COLUMN = NORTHERN[0], OUTER[1]
ROWS, COLUMNS = JO * 4, BOS * 4
# The widths of the streets in metres: the Suzaku avenue, the Nijō avenue before the palace, the other avenues, the
# streets halfway between them, and the lanes.
SUZAKU, NIJO, AVENUE, HALF, LANE = 74.0, 37.0, 24.0, 12.0, 7.0


@dataclass(frozen=True)
class Street:
    name: str
    line: shapely.LineString
    width: float
    # The blocks on either side, as (side, row, column).
    beside: tuple[tuple[str, int, int], ...]


def origin() -> tuple[float, float]:
    x, y = place.spot(list(SUZAKUMON))
    return x, y - NIJO_SOUTH


def placed(shape: BaseGeometry) -> BaseGeometry:
    """A shape drawn in the plan's own metres (east of the axis, north of the Nijō avenue) on the city's plane."""
    x, y = origin()
    return shapely.affinity.translate(shapely.affinity.rotate(shape, -TURN, origin=(0, 0)), x, y)


def to_plan(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Places on the city's plane in the plan's own metres."""
    ox, oy = origin()
    a = np.radians(TURN)
    dx, dy = np.asarray(x) - ox, np.asarray(y) - oy
    return dx * np.cos(a) - dy * np.sin(a), dx * np.sin(a) + dy * np.cos(a)


def _u(column: int) -> float:
    """The middle line west of a column on the east side, in the plan's metres."""
    return column * TSUBO


def _v(row: int) -> float:
    """The middle line north of a row."""
    return 2 * BO - row * TSUBO


def width(line: int) -> float:
    """The width of the street on the middle line numbered `line`, counting lines 133 m apart."""
    if line % 4 == 0:
        return AVENUE
    return HALF if line % 2 == 0 else LANE


def exists(side: str, row: int, column: int) -> bool:
    if column < 0:
        return False
    if 0 <= row < ROWS and column < COLUMNS:
        return True
    if side == "east":
        return OUTER[0] <= column <= OUTER[1] and OUTER_ROWS[0] <= row <= OUTER_ROWS[1]
    return NORTHERN[0] <= row <= NORTHERN[1] and NORTHERN_COLUMNS[0] <= column <= NORTHERN_COLUMNS[1]


def _sides(column: int) -> tuple[float, float]:
    west = SUZAKU / 2 if column == 0 else width(column) / 2
    return _u(column) + west, _u(column + 1) - width(column + 1) / 2


def _ends(row: int) -> tuple[float, float]:
    north = width(row) / 2
    south = NIJO / 2 if row + 1 == 8 else width(row + 1) / 2
    return _v(row) - north, _v(row + 1) + south


def block(side: str, row: int, column: int) -> shapely.Polygon:
    """A block in the plan's metres turned onto the city's plane."""
    (a, b), (n, s) = _sides(column), _ends(row)
    sign = 1 if side == "east" else -1
    return placed(shapely.box(min(a * sign, b * sign), s, max(a * sign, b * sign), n))


def blocks(side: str, rows: tuple[int, int], columns: tuple[int, int]) -> list[tuple[tuple[str, int, int], shapely.Polygon]]:
    """The blocks of a range of rows and columns, both ends included."""
    return [((side, r, c), block(side, r, c)) for r in range(rows[0], rows[1] + 1) for c in range(columns[0], columns[1] + 1) if exists(side, r, c)]


def area(entry: dict) -> BaseGeometry:
    """The ground of a hand-written range of blocks, `side`, `rows` and `columns`, with the streets between them."""
    sides = ["east", "west"] if entry["side"] == "both" else [entry["side"]]
    return shapely.union_all([shape.buffer(TSUBO / 8, join_style="mitre") for side in sides for _, shape in blocks(side, entry["rows"], entry["columns"])])


def every() -> list[tuple[tuple[str, int, int], shapely.Polygon]]:
    return [*blocks("east", (FIRST_ROW, ROWS - 1), (0, LAST_COLUMN)), *blocks("west", (FIRST_ROW, ROWS - 1), (0, LAST_COLUMN))]


def outline() -> BaseGeometry:
    """The whole city to the outer side of its edge streets."""
    return shapely.union_all([shape.buffer(TSUBO / 2 - 4, join_style="mitre") for _, shape in every()]).buffer(-TSUBO / 2 + 4 + AVENUE / 2, join_style="mitre")


def streets() -> list[Street]:
    """Every street of the plan, as pieces between two crossings, with the blocks beside each."""
    out = []
    for side, sign in (("east", 1), ("west", -1)):
        for c in range(0, LAST_COLUMN + 2):
            if c == 0 and side == "west":
                continue
            for r in range(FIRST_ROW, ROWS):
                beside = tuple((s, r, cc) for s, cc in ([("east", 0), ("west", 0)] if c == 0 else [(side, c - 1), (side, c)]) if exists(s, r, cc))
                if not beside:
                    continue
                line = shapely.LineString([(sign * _u(c), _v(r)), (sign * _u(c), _v(r + 1))])
                out.append(Street("Suzaku" if c == 0 else "", placed(line), SUZAKU if c == 0 else width(c), beside))
        for r in range(FIRST_ROW, ROWS + 1):
            for c in range(LAST_COLUMN + 1):
                beside = tuple((side, rr, c) for rr in (r - 1, r) if exists(side, rr, c))
                if not beside:
                    continue
                line = shapely.LineString([(sign * _u(c), _v(r)), (sign * _u(c + 1), _v(r))])
                out.append(Street("Nijō" if r == 8 else "", placed(line), NIJO if r == 8 else width(r), beside))
    return out
