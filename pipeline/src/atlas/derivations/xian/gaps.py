"""Where today's outlines miss houses that satellites see, and the paved ground between the blocks of today.

Overture's outlines of Xi'an cover about two thirds of the ground that GHS-BUILT-S counts as built on in 2020, and in
some hectares far less. There houses are laid out by rule until the hectare holds about as much as the satellites saw.
Between the blocks of flats the ground is paved from the year the satellites first saw the hectare built on.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import clean
from atlas.derivations.city.lots import halves
from atlas.derivations.city.today import Outline
from atlas.importers import ghsl_built

# Hectares, as GHS-BUILT-S counts them.
CELL = 100.0
# A hectare with more than this many square metres built on, by the satellites, and less than this share of it in the
# outlines, gets houses until the outlines hold this share of what the satellites saw.
SEEN, SHORT, FILL = 1200.0, 0.4, 0.75
# Lots of low houses and of blocks of flats, in square metres, and the room kept around each.
LOT, FLATS, ROOM = 320.0, 1400.0, (2.5, 9.0)
# Higher than this on average, a hectare's houses are blocks of flats.
HIGH = 15.0
# Paved from the year in which so many square metres of a hectare were built on. What stood in 1975 came after this year.
PAVED, FIRST = 2000.0, 1960


def hectares() -> tuple[np.ndarray, np.ndarray]:
    """The middles of the city's hectares, row by row from the south-west."""
    edge = place.HALF * 0.97
    middles = np.arange(-edge + CELL / 2, edge, CELL)
    x, y = np.meshgrid(middles, middles)
    return x.ravel(), y.ravel()


def _squares(shape: shapely.Geometry, size: float) -> dict[tuple[int, int], shapely.Geometry]:
    """The parts of a large shape in squares of `size` metres, a metre wider on each side, first cut into columns for speed."""
    edge, out = place.HALF * 0.97, {}
    count = int(np.ceil(2 * edge / size))
    for i in range(count):
        west = i * size - edge
        column = shapely.clip_by_rect(shape, west - 1, -edge - 1, west + size + 1, edge + 1)
        for j in range(count):
            south = j * size - edge
            out[i, j] = shapely.make_valid(shapely.clip_by_rect(column, west - 1, south - 1, west + size + 1, south + size + 1))
    return out


def filled(rows: list[Outline], data_dir: Path, closed: shapely.Geometry, *, cells: int = 0, part: slice = slice(None)) -> list[Outline]:
    """Houses where the satellites see more built ground than the outlines hold. With `cells`, `closed` is first cut into
    squares of so many hectares a side, which a city with many gaps and streets needs. `part` takes some of the hectares, so
    that processes can share them."""
    x, y = hectares()
    seen = built.shares(data_dir, x, y)[:, -1]
    high = built.heights(data_dir, x, y)
    shapes = [r.shape for r in rows]
    middles = np.array([[r.middle.x, r.middle.y] for r in rows])
    edge = place.HALF * 0.97
    column = np.floor((middles[:, 0] + edge) / CELL).astype(int)
    row = np.floor((middles[:, 1] + edge) / CELL).astype(int)
    side = len(np.arange(-edge + CELL / 2, edge, CELL))
    ok = (column >= 0) & (column < side) & (row >= 0) & (row < side)
    held = np.zeros(side * side)
    np.add.at(held, row[ok] * side + column[ok], shapely.area(np.array(shapes, dtype=object))[ok])
    tree = shapely.STRtree(shapes)
    around = {room: shapely.buffer(np.array(shapes, dtype=object), room, quad_segs=1) for room in ROOM}
    shapely.prepare(closed)
    squares = _squares(closed, cells * CELL) if cells else {}
    out = []
    for i in np.flatnonzero((seen > SEEN) & (held < SHORT * seen))[part].tolist():
        rng = np.random.default_rng(i)
        cell = shapely.box(x[i] - CELL / 2, y[i] - CELL / 2, x[i] + CELL / 2, y[i] + CELL / 2)
        flats = high[i] > HIGH
        lot, room = (FLATS, ROOM[1]) if flats else (LOT, ROOM[0])
        near = tree.query(cell.buffer(room))
        free = cell.difference(shapely.union_all(around[room][near])) if len(near) else cell
        free = free.difference(squares[i % side // cells, i // side // cells] if cells else closed)
        need = FILL * seen[i] - held[i]
        pieces = [p for part in place.polygons(free) if part.area > lot * 0.5 for p in halves(part, lot, 0.0, rng)]
        for k in rng.permutation(len(pieces)).tolist():
            if need <= 0:
                break
            house = clean(pieces[k].buffer(-room / 2, join_style="mitre"), 0.8)
            if house is None or house.area < 40:
                continue
            need -= house.area
            out.append(Outline(f"ghs.{i}.{k}", {"building": "yes"}, house, house.centroid))
    return out


def paving(data_dir: Path, keep_out: shapely.Geometry) -> list[tuple[shapely.Geometry, int, int]]:
    """The ground of the hectares that were built on, each from the year it first was, outside `keep_out`."""
    x, y = hectares()
    shares = built.shares(data_dir, x, y)
    over = shares >= PAVED
    first = np.where(over.any(axis=1), np.argmax(over, axis=1), -1)
    out = []
    for epoch, year in enumerate(ghsl_built.EPOCHS):
        at = first == epoch
        if not at.any():
            continue
        boxes = shapely.box(x[at] - CELL / 2, y[at] - CELL / 2, x[at] + CELL / 2, y[at] + CELL / 2)
        ground = shapely.union_all(boxes).buffer(-20).buffer(20).difference(keep_out)
        out.append((ground, FIRST if epoch == 0 else year - 4, place.NOW))
    return out
