"""The plan of the Silla capital: blocks (bang) between straight streets.

Digs east of Hwangnyongsa (1987 to 2002) found a whole block with the streets around it, 167.5 m from east to west and
172.5 m from north to south between the middle lines of the streets. Most streets were 5.5 to 7.5 m wide and a few
avenues about 15 to 23 m. Hwangnyongsa took four blocks, and the temples of the 7th century stand turned about 3 degrees
west of north. The plan here repeats that block over the whole plain, placed on the crossing at the south-west corner of
Hwangnyongsa's four blocks. Which blocks were laid out, and when, is written in
content/gyeongju/geography.yaml (`wards`): the plan never covered the tombs, the palaces or the hills, and its
blocks differ in size from place to place, which this one plan does not show.

Columns count east from the column of Hwangnyongsa (0) and rows north from its row (0).
"""

from __future__ import annotations

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place

# The crossing at the south-west corner of Hwangnyongsa's blocks, and the turn of the plan from north, clockwise.
ORIGIN = (35.83540, 129.23070)
TURN = -3.0
# From middle line to middle line, east to west and north to south.
EAST, NORTH = 167.5, 172.5
# Every so many lines is an avenue, and the widths of avenues and streets in metres.
EVERY = 4
AVENUE, STREET = 16.0, 7.0
# The columns and rows that the plan reaches at most: from the Hyeongsan to the foot of Myeonghwalsan, and from the
# Namcheon to beyond the Bukcheon.
COLUMNS, ROWS = (-17, 7), (-9, 16)


def width(line: int) -> float:
    return AVENUE if line % EVERY == 0 else STREET


def placed(shape: BaseGeometry) -> BaseGeometry:
    """A shape in the plan's own metres (east and north of the origin, along its lines) on the city's plane."""
    x, y = place.spot(list(ORIGIN))
    return shapely.affinity.translate(shapely.affinity.rotate(shape, -TURN, origin=(0, 0)), x, y)


def block(column: int, row: int) -> shapely.Polygon:
    """A block between its streets."""
    west, east = column * EAST + width(column) / 2, (column + 1) * EAST - width(column + 1) / 2
    south, north = row * NORTH + width(row) / 2, (row + 1) * NORTH - width(row + 1) / 2
    return placed(shapely.box(west, south, east, north))


def middle(column: int, row: int) -> shapely.Point:
    return placed(shapely.Point((column + 0.5) * EAST, (row + 0.5) * NORTH))


def blocks(area: BaseGeometry) -> list[tuple[tuple[int, int], shapely.Polygon]]:
    """The blocks whose middle lies in an area."""
    shapely.prepare(area)
    return [((c, r), block(c, r)) for c in range(COLUMNS[0], COLUMNS[1] + 1) for r in range(ROWS[0], ROWS[1] + 1) if area.contains(middle(c, r))]


def streets(keys: set[tuple[int, int]]) -> list[tuple[shapely.LineString, float, tuple[tuple[int, int], ...]]]:
    """The streets around a set of blocks, as pieces between two crossings, each with its width and the blocks beside it."""
    out = {}
    for c, r in keys:
        sides = {
            ("v", c, r): ((c * EAST, r * NORTH), (c * EAST, (r + 1) * NORTH), width(c), ((c - 1, r), (c, r))),
            ("v", c + 1, r): (((c + 1) * EAST, r * NORTH), ((c + 1) * EAST, (r + 1) * NORTH), width(c + 1), ((c, r), (c + 1, r))),
            ("h", c, r): ((c * EAST, r * NORTH), ((c + 1) * EAST, r * NORTH), width(r), ((c, r - 1), (c, r))),
            ("h", c, r + 1): ((c * EAST, (r + 1) * NORTH), ((c + 1) * EAST, (r + 1) * NORTH), width(r + 1), ((c, r), (c, r + 1))),
        }
        for key, (start, end, wide, beside) in sides.items():
            if key not in out:
                out[key] = (placed(shapely.LineString([start, end])), wide, tuple(k for k in beside if k in keys))
    return list(out.values())


def to_plan(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Places on the city's plane in the plan's own metres."""
    ox, oy = place.spot(list(ORIGIN))
    a = np.radians(TURN)
    dx, dy = np.asarray(x) - ox, np.asarray(y) - oy
    return dx * np.cos(a) - dy * np.sin(a), dx * np.sin(a) + dy * np.cos(a)
