"""The plan of Heian-kyō: its avenues, lanes and blocks, as the Engishiki gives their widths.

Every block (machi) was 40 jō square, and the streets between them 4 jō wide for a lane (kōji), 8 to 12 for an avenue
(ōji), 17 for Nijō and 28 for the Suzaku avenue. Today's streets of the eastern half follow the old ones, so the plan is
placed on them: one jō is 3.003 m, the middle of the Suzaku avenue lies 678.6 m west of the city's middle, and the north
side of Ichijō avenue 2,938.8 m north of it. These numbers fit 27 of today's streets within 25 m (content/kyoto/geography.yaml
says how they were measured). The western half mirrors the eastern one.

Rows of blocks count from 0 in the north (Ichijō to Nijō are rows 0 to 9) to 37 in the south, and columns from 0 beside
the Suzaku avenue to 15 at the edge, on the east (Sakyō) or the west (Ukyō).
"""

from __future__ import annotations

from dataclasses import dataclass

import shapely
from shapely.geometry.base import BaseGeometry

JO = 3.0032
SUZAKU, NORTH = -678.6, 2938.8
BLOCK = 40
# The streets east of the Suzaku avenue, each after a block, with their widths in jō. The last is the city's edge.
ACROSS = (("Bōjō", 4), ("Mibu", 8), ("Kushige", 4), ("Ōmiya", 12), ("Inokuma", 4), ("Horikawa", 8), ("Abura", 4), ("Nishinotōin", 8),
          ("Machijiri", 4), ("Muromachi", 4), ("Karasuma", 4), ("Higashinotōin", 8), ("Takakura", 4), ("Made", 4), ("Tomi", 4), ("Higashikyōgoku", 10))
# The west mirrors the east. Its streets' names are left out, as few are sure.
WEST = tuple((f"west {i + 1}", width) for i, (_, width) in enumerate(ACROSS))
# The streets from the north, each before a row of blocks but the first. The first lies at the city's north edge.
DOWN = (("Ichijō", 10), ("Ōgimachi", 4), ("Tsuchimikado", 10), ("Takatsukasa", 4), ("Konoe", 10), ("Kadenokōji", 4), ("Nakamikado", 10), ("Kasuga", 4),
        ("Ōimikado", 10), ("Reizei", 4), ("Nijō", 17), ("Oshi", 4), ("Sanjōbōmon", 4), ("Ane", 4), ("Sanjō", 8), ("Rokkaku", 4), ("Shijōbōmon", 4),
        ("Nishiki", 4), ("Shijō", 8), ("Aya", 4), ("Gojōbōmon", 4), ("Takatsuji", 4), ("Gojō", 8), ("Higuchi", 4), ("Rokujōbōmon", 4), ("Yamamomo", 4),
        ("Rokujō", 8), ("Sameushi", 4), ("Shichijōbōmon", 4), ("Kita", 4), ("Shichijō", 8), ("Shio", 4), ("Hachijōbōmon", 4), ("Ume", 4),
        ("Hachijō", 8), ("Hari", 4), ("Kujōbōmon", 4), ("Shinano", 4), ("Kujō", 12))
ROWS, COLUMNS = len(DOWN) - 1, len(ACROSS)
SUZAKU_WIDTH = 28


@dataclass(frozen=True)
class Street:
    name: str
    # Metres on the city's plane.
    line: shapely.LineString
    width: float
    # The blocks on either side, as (side, row, column).
    beside: tuple[tuple[str, int, int], ...]


def _edges(widths: list[int], start: float) -> list[tuple[float, float]]:
    """The near and far edge of every block in jō, after a first street from `start`."""
    out, at = [], start
    for width in widths:
        out.append((at, at + BLOCK))
        at += BLOCK + width
    return out


def _columns() -> dict[str, list[tuple[float, float]]]:
    """Each side's blocks as the near and far x in metres, from the Suzaku avenue out."""
    east = [(SUZAKU + a * JO, SUZAKU + b * JO) for a, b in _edges([w for _, w in ACROSS], SUZAKU_WIDTH / 2)]
    west = [(SUZAKU - a * JO, SUZAKU - b * JO) for a, b in _edges([w for _, w in WEST], SUZAKU_WIDTH / 2)]
    return {"east": east, "west": west}


def _rows() -> list[tuple[float, float]]:
    """Each row of blocks as its north and south y in metres."""
    return [(NORTH - a * JO, NORTH - b * JO) for a, b in _edges([w for _, w in DOWN[1:]], DOWN[0][1])]


def block(side: str, row: int, column: int) -> shapely.Polygon:
    (x0, x1), (y0, y1) = _columns()[side][column], _rows()[row]
    return shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def blocks(side: str, rows: tuple[int, int], columns: tuple[int, int]) -> list[tuple[tuple[str, int, int], shapely.Polygon]]:
    """The blocks of a range of rows and columns, both ends included."""
    return [((side, r, c), block(side, r, c)) for r in range(rows[0], rows[1] + 1) for c in range(columns[0], columns[1] + 1)]


def area(entry: dict) -> BaseGeometry:
    """The ground of a hand-written range of blocks: `side`, `rows` and `columns`, with the streets between them."""
    sides = ["east", "west"] if entry["side"] == "both" else [entry["side"]]
    return shapely.union_all([shape.buffer(BLOCK * JO / 4, join_style="mitre") for side in sides for _, shape in blocks(side, entry["rows"], entry["columns"])])


def streets() -> list[Street]:
    """Every street of the plan, as pieces between two crossings, with the blocks beside each."""
    columns, rows = _columns(), _rows()
    out = []
    # The middle of each street that runs north and south on a side, from the Suzaku avenue out, and of each that runs east and west.
    xs = {side: [SUZAKU] + [cols[c][1] + (1 if side == "east" else -1) * w / 2 * JO for c, (_, w) in enumerate(names)]
          for side, cols, names in (("east", columns["east"], ACROSS), ("west", columns["west"], WEST))}
    ys = [rows[0][0] + DOWN[0][1] / 2 * JO] + [rows[r][1] - DOWN[r + 1][1] / 2 * JO for r in range(ROWS)]
    for side, names in (("east", ACROSS), ("west", WEST)):
        for c in range(COLUMNS + 1):
            name, width = ("Suzaku", SUZAKU_WIDTH) if c == 0 else names[c - 1]
            if c == 0 and side == "west":
                continue
            for r in range(ROWS):
                beside = [(s_, r, cc) for s_, cc in ([("east", 0), ("west", 0)] if c == 0 else [(side, c - 1), (side, c)]) if cc < COLUMNS]
                out.append(Street(name, shapely.LineString([(xs[side][c], ys[r]), (xs[side][c], ys[r + 1])]), width * JO, tuple(beside)))
        for r in range(ROWS + 1):
            name, width = DOWN[r]
            for c in range(COLUMNS):
                beside = [(side, rr, c) for rr in (r - 1, r) if 0 <= rr < ROWS]
                out.append(Street(name, shapely.LineString([(xs[side][c], ys[r]), (xs[side][c + 1], ys[r])]), width * JO, tuple(beside)))
    return out
