"""The houses of Teotihuacan on its grid, of which nobody has mapped each for us, so they are laid out by rule.

The city's streets and walls all ran about 15.5 degrees east of north, and its people lived in about 2,000 walled compounds of
several families, most of them about 57 metres long and wide, with alleys between them. content/teotihuacan/geography.yaml
has the grid, the parts of the city by how thickly they were built on, and the share of the compounds that stood in each
year. Before the compounds, houses of adobe stood around yards on the same grid, and after the city's fall smaller ones in its ruins.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard

# How long the broken walls of a compound still showed above the ground after its people had left.
RUINS = (120, 420)
# The least that a compound measures on a side, in metres.
SMALLEST = 14.0


@dataclass
class Block:
    """A square of the grid: its middle, its sides across and along the grid, and its turn from north."""

    x: float
    y: float
    across: float
    along: float
    turn: float

    def part(self, left: float, right: float, near: float, far: float) -> shapely.Polygon:
        """A rectangle inside the block, in shares of its sides from its south-western corner."""
        a = np.radians(self.turn)
        e, n = (np.array([np.cos(a), -np.sin(a)]), np.array([np.sin(a), np.cos(a)]))
        ring = [np.array([self.x, self.y]) + e * (u - 0.5) * self.across + n * (v - 0.5) * self.along for u, v in ((left, near), (right, near), (right, far), (left, far))]
        return shapely.Polygon(ring)


def blocks(grid: dict) -> list[Block]:
    """The squares of the whole grid, around the point `at`, on the middle of the Avenue of the Dead."""
    (x0, y0), turn, step, lane = place.spot(grid["at"]), grid["turn"], grid["step"], grid["lane"]
    a, reach = np.radians(turn), int(grid["reach"] / step) + 1
    out = []
    for i in range(-reach, reach):
        for j in range(-reach, reach):
            e, n = (i + 0.5) * step, (j + 0.5) * step
            out.append(Block(x0 + e * np.cos(a) + n * np.sin(a), y0 - e * np.sin(a) + n * np.cos(a), step - lane, step - lane, turn))
    return out


def years(levels: list, rank: float, slack: int, rng: np.random.Generator) -> list[tuple[int, int]]:
    """When more than `rank` of something stood, by its share in each of some years."""
    at, share = np.array([place.year(y) for y, _ in levels]), np.array([s for _, s in levels], float)
    every = np.arange(at[0], at[-1] + 1)
    edges = np.flatnonzero(np.diff(np.concatenate([[False], np.interp(every, at, share) > rank, [False]]).astype(int)))
    return [(int(every[p]) + int(rng.integers(0, slack)), int(every[min(q, len(every) - 1)]) + int(rng.integers(0, slack))) for p, q in zip(edges[::2], edges[1::2], strict=True)]


def compound(block: Block, box: tuple[float, float, float, float], rng: np.random.Generator) -> shapely.Polygon:
    """Rooms wall to wall around patios, one of them larger, behind one outer wall."""
    left, right, near, far = box
    outer = block.part(left, right, near, far)
    wide, deep = (right - left) * block.across, (far - near) * block.along
    columns, rows = max(1, round(wide / 24)), max(1, round(deep / 24))
    main = (int(rng.integers(columns)), int(rng.integers(rows)))
    holes = []
    for i in range(columns):
        for j in range(rows):
            share = rng.uniform(0.42, 0.52) if (i, j) == main else rng.uniform(0.2, 0.36)
            cu, cv = (i + 0.5 + rng.uniform(-0.1, 0.1)) / columns, (j + 0.5 + rng.uniform(-0.1, 0.1)) / rows
            du, dv = share / columns / 2, share * rng.uniform(0.85, 1.15) / rows / 2
            hole = block.part(left + (cu - du) * (right - left), left + (cu + du) * (right - left), near + (cv - dv) * (far - near), near + (cv + dv) * (far - near))
            if outer.buffer(-3).contains(hole):
                holes.append(hole.exterior.coords)
    return shapely.geometry.polygon.orient(shapely.Polygon(outer.exterior.coords, holes))


def boxes(rng: np.random.Generator) -> list[tuple[float, float, float, float]]:
    """How a block is shared out: mostly one compound, else two side by side, or a small one and a larger one."""
    throw, edge = rng.random(), 3.0 / 57
    if throw < 0.82:
        return [(0, 1, 0, 1)]
    cut = rng.uniform(0.42, 0.62)
    if throw < 0.9:
        return [(0, cut - edge / 2, 0, 1), (cut + edge / 2, 1, 0, 1)]
    if throw < 0.97:
        return [(0, 1, 0, cut - edge / 2), (0, 1, cut + edge / 2, 1)]
    return [(0, cut, 0, cut)]


def yards(block: Block, count: int, rng: np.random.Generator) -> list[shapely.Polygon]:
    """Small houses of a few rooms, loosely placed in the block and turned with the grid."""
    out = []
    for i in rng.permutation(9)[:count]:
        u, v = (i % 3 + rng.uniform(0.25, 0.75)) / 3, (i // 3 + rng.uniform(0.25, 0.75)) / 3
        du, dv = rng.uniform(4, 8) / block.across, rng.uniform(4, 8) / block.along
        shape = block.part(max(u - du, 0), min(u + du, 1), max(v - dv, 0), min(v + dv, 1))
        out.append(shapely.geometry.polygon.orient(courtyard(shape, 3.6) if rng.random() < 0.45 else shape))
    return out


def city(geography: dict, closed: BaseGeometry, seed: int = 450) -> list[Building]:
    """Every house of the city on its grid. Nothing stands on `closed` ground in any age."""
    plan = geography["city"]
    rng = np.random.default_rng(seed)
    parts = [(place.area(g["area"]), g["share"]) for g in plan["grounds"]]
    for shape in [closed, *(s for s, _ in parts)]:
        shapely.prepare(shape)
    out: list[Building] = []
    for block in blocks(plan["grid"]):
        # Every square throws the same number of dice, so that a change at one end of the city leaves the rest as it was.
        own = np.random.default_rng(rng.integers(1 << 32))
        middle = shapely.Point(block.x, block.y)
        share = next((s for shape, s in parts if shape.contains(middle)), 0.0)
        if own.random() >= share or closed.contains(middle):
            continue
        out += _block(block, plan, closed, own)
    return out


def _block(block: Block, plan: dict, closed: BaseGeometry, rng: np.random.Generator) -> list[Building]:
    out: list[Building] = []
    rank = rng.random()
    stood = years(plan["compounds"], rank, 12, rng)
    came = stood[0][0] if stood else place.NOW
    for box in boxes(rng):
        shape = compound(block, box, rng)
        if closed.intersects(shape):
            # The compound gives way to the street or the platform beside it, if enough of it is left.
            left = shapely.Polygon(shape.exterior).difference(closed.buffer(1.5, quad_segs=1, join_style="mitre"))
            pieces = [p for p in place.polygons(left) if p.area > SMALLEST**2]
            if not pieces:
                continue
            shape = shapely.geometry.polygon.orient(courtyard(max(pieces, key=lambda p: p.area), 7.0))
        height, own = float(rng.uniform(3.6, 5.2)), int(rng.integers(1, 32000))
        for start, end in stood:
            out.append(Building(shape, "teotihuacano", height, start, end, seed=own))
            out += _walls(out[-1], rng)
    early = years(plan["houses"], rng.random(), 14, rng)
    for shape in yards(block, int(rng.integers(3, 8)), rng):
        if closed.intersects(shape):
            continue
        for start, end in early:
            if min(end, came) - start >= 12:
                out.append(Building(shape, "adobe" if start > -60 or rng.random() < 0.5 else "hut", float(rng.uniform(2.6, 3.6)), start, min(end, came), seed=int(rng.integers(1, 32000)), paved=False))
    after = years(plan["after"], rng.random(), 25, rng)
    for shape in yards(block, int(rng.integers(3, 7)), rng) if after else []:
        for start, end in after:
            if not closed.intersects(shape):
                out.append(Building(shape, "adobe", float(rng.uniform(2.5, 3.4)), start, end, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def _walls(house: Building, rng: np.random.Generator) -> list[Building]:
    """What a compound left behind: pieces of its outer wall and of those around its patios, until earth covered them."""
    out = []
    until = house.end + int(rng.integers(*RUINS))
    shell = house.shape.difference(house.shape.buffer(-1.3, join_style="mitre"))
    (x, y), turn = house.shape.centroid.coords[0], rng.uniform(0, np.pi)
    cuts = shapely.union_all([shapely.LineString([(x - 90 * np.cos(a), y - 90 * np.sin(a)), (x + 90 * np.cos(a), y + 90 * np.sin(a))]).buffer(rng.uniform(2, 6), quad_segs=1)
                              for a in (turn, turn + rng.uniform(1.0, 2.1))])
    for piece in place.polygons(shell.difference(cuts)):
        if piece.area > 4 and rng.random() < 0.6:
            out.append(replace(house, shape=shapely.geometry.polygon.orient(piece), kind="ruin", height=float(rng.uniform(0.8, 2.2)), start=house.end, end=until, paved=False))
    return out
