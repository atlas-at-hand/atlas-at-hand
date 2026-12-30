"""Trees: today's parks, woods and avenues, and the country around a city in every age.

Their places are drawn by chance inside the mapped land. The country's trees before today are an estimate.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building

CELL = 12.0
# The trees of the country around the Mediterranean.
SOUTHERN = {"round": 0.62, "olive": 0.24, "pine": 0.08, "cypress": 0.06}
# Of Sweden and Finland: spruce and Scots pine, with birch, which also grows at the edges of woods (Woods.close).
NORDIC = {"spruce": 0.45, "scots": 0.35, "birch": 0.2}
# Of Denmark: woods of beech and oak (drawn round), with some birch. Spruce was planted from 1800 on. A kind with a year
# after its name stands from that year on, and a broad-leaved tree stands in its place before.
DANISH = {"round": 0.8, "birch": 0.06, "spruce 1800": 0.14}


class Built:
    """From which year on houses stand around a place, on a coarse grid."""

    def __init__(self, buildings: list[Building]):
        self.size = int(2 * place.HALF / CELL)
        self.spans: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for b in buildings:
            x0, y0, x1, y1 = b.shape.bounds
            (c0, c1), (r0, r1) = ((int((lo - 2 + place.HALF) // CELL), int((hi + 2 + place.HALF) // CELL)) for lo, hi in ((x0, x1), (y0, y1)))
            for c in range(max(c0, 0), min(c1, self.size - 1) + 1):
                for r in range(max(r0, 0), min(r1, self.size - 1) + 1):
                    self.spans.setdefault((c, r), []).append((b.start, b.end))

    def free(self, x: float, y: float, start: int, end: int) -> tuple[int, int] | None:
        """The longest part of a span of years in which nothing stands there."""
        taken = sorted(self.spans.get((int((x + place.HALF) // CELL), int((y + place.HALF) // CELL)), []))
        best, at = None, start
        for a, b in [*taken, (end, end)]:
            if min(a, end) - at > (best[1] - best[0] if best else 30):
                best = (at, min(a, end))
            at = max(at, b)
        return best

    def taken(self, x: float, y: float, start: int, end: int) -> bool:
        """Whether anything stands near there in some of these years."""
        return any(a < end and start < b for a, b in self.spans.get((int((x + place.HALF) // CELL), int((y + place.HALF) // CELL)), ()))


def scatter(shape, count: int, rng: np.random.Generator) -> np.ndarray:
    x0, y0, x1, y1 = shape.bounds
    tries = rng.uniform((x0, y0), (x1, y1), (int(count * max(1.0, (x1 - x0) * (y1 - y0) / max(shape.area, 1)) * 1.1) + 1, 2))
    return tries[shapely.contains_xy(shape, tries[:, 0], tries[:, 1])][:count]


class Planting:
    """Collects the trees of a city. Each stands in the longest part of its years in which no house needs its place."""

    def __init__(self, water, buildings: list[Building], seed: int = 7):
        self.rng = np.random.default_rng(seed)
        self.built = Built(buildings)
        self.water = water.buffer(3)
        shapely.prepare(self.water)
        self.rows: list[tuple] = []

    def add(self, x: float, y: float, height: float, kind: str, start: int, end: int) -> None:
        if max(abs(x), abs(y)) > place.HALF * 0.97 or self.water.contains(shapely.Point(x, y)):
            return
        for name, first, last in in_years(kind, start, end, self.rng):
            if span := self.built.free(x, y, first, last):
                self.rows.append((round(x, 1), round(y, 1), round(height, 1), TREES[name], *span))

    def parks(self, green: list, kinds: dict[str, float]) -> None:
        """Today's parks and woods, each with its square metres per tree."""
        for shape, dense in green:
            near = float(np.hypot(*shape.centroid.coords[0])) < 6000
            for x, y in scatter(shape, int(shape.area / (dense if near else dense * 2.2)), self.rng):
                kind = self.rng.choice(list(kinds), p=list(kinds.values()))
                self.add(x, y, self.rng.uniform(13, 22) if kind == "pine" else self.rng.uniform(8, 16), kind, 1890, place.NOW)

    def avenues(self, lines: list) -> None:
        """A row on each side of a street, from a year on."""
        for line, start in lines:
            for at in np.arange(6, line.length, 13.0):
                p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
                dx, dy = q.x - p.x, q.y - p.y
                for side in (-1, 1):
                    self.add(p.x - dy * 8 * side, p.y + dx * 8 * side, self.rng.uniform(9, 15), "round", start, place.NOW)

    def country(self, count: int = 2600, kinds: dict[str, float] = SOUTHERN) -> None:
        """Groups of trees, thicker before there were fields."""
        rng = self.rng
        for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (count, 2))):
            early = i % 3 == 0
            for dx, dy in rng.normal(0, 45, (int(rng.integers(5, 16)), 2)):
                kind = rng.choice(list(kinds), p=list(kinds.values()))
                start, end = (-1100, int(rng.integers(-500, 0))) if early else (int(rng.integers(-1050, 100)), 1950)
                self.add(x + dx, y + dy, rng.uniform(5, 13) if kind != "olive" else rng.uniform(4, 6.5), kind, start, end)

    def all(self) -> np.ndarray:
        return np.array(self.rows, float) if self.rows else np.empty((0, 6))


def in_years(kind: str, start: int, end: int, rng: np.random.Generator) -> list[tuple[str, int, int]]:
    """A kind named with the year it was first planted, as "spruce 1800", is a broad-leaved tree until a few decades
    after that year."""
    name, _, since = kind.partition(" ")
    if not since or start >= int(since):
        return [(name, start, end)]
    change = int(since) + int(rng.integers(0, 80))
    return [(k, a, b) for k, a, b in (("round", start, min(end, change)), (name, change + 5, end)) if b - a >= 5]


# Trees along each side of a stand, and the order in which the map draws them: the first stands alone far away, the
# first four close by, and all sixteen up close. web/src/city/cityShaders.ts has the same order.
STAND = 4
ORDER = np.array([((i & 1) << 1 | (i >> 2) & 1, ((i >> 1) & 1) << 1 | (i >> 3) & 1) for i in range(STAND * STAND)], float) - (STAND - 1) / 2


class Woods:
    """Closed woods, as stands of 16 trees, each tree `spacing` square metres. A tile stores a stand as one row, and the
    map draws its trees in full close by, a quarter of them further away and one of them beyond (web/src/gl/cityLayer.ts),
    so a wood of hundreds of trees a hectare costs a sixteenth of the bytes. A city opts in by giving a Woods to the
    planting of its `forests` (st_petersburg/trees.py) and `woods.stands()` to buildings.write.

    The stands lie in a grid, which shows as rows like an orchard's once the trees stand wide apart. With `loose` each
    stand lies anywhere up to half its side from its place and has a side of its own, and one tree in seven is missing.
    """

    def __init__(self, spacing: float = 40.0, loose: bool = False):
        self.side = STAND * float(np.sqrt(spacing))
        self.loose = loose
        self.rows: list[tuple] = []

    def close(self, planting: Planting, shape, kinds: dict[str, float], start: int, last: int, height: tuple[float, float] = (15, 25)) -> None:
        """Fill `shape` with stands of trees of `kinds`, which stand from `start` and are cut down in the decades around
        `last`. Birch grows at the edges where the kinds have it. Trees that would stand in the water or on a house in
        their years are left out of their stand, and a stand is cleared once houses stand at its middle."""
        rng, side = planting.rng, self.side
        x0, y0, x1, y1 = shape.bounds
        shift = rng.uniform(0, side, 2)
        xs, ys = np.meshgrid(np.arange(x0 - shift[0], x1 + side, side), np.arange(y0 - shift[1], y1 + side, side))
        middles = np.column_stack([xs.ravel(), ys.ravel()])
        middles = middles[shapely.intersects_xy(shape.buffer(side * 0.75), middles[:, 0], middles[:, 1])]
        if not len(middles):
            return
        sides = np.full(len(middles), side)
        if self.loose:
            middles = middles + rng.uniform(-side / 2, side / 2, middles.shape)
            sides = side * rng.uniform(0.7, 1.3, len(middles))
        trees = middles[:, None, :] + ORDER[None, :, :] * (sides[:, None, None] / STAND)
        flat = trees.reshape(-1, 2)
        inside = shapely.contains_xy(shape, flat[:, 0], flat[:, 1]) & ~shapely.contains_xy(planting.water, flat[:, 0], flat[:, 1])
        inside &= np.abs(flat).max(axis=1) < place.HALF * 0.97
        inside = inside.reshape(len(middles), -1)
        if self.loose:
            inside &= rng.random(inside.shape) > 1 / 7
        names = list(kinds)
        shares = np.array(list(kinds.values()), float)
        shares /= shares.sum()
        edge = shapely.distance(shape.boundary, shapely.points(middles)) < side * 1.2
        birch = next((n for n in names if n.partition(" ")[0] == "birch"), None)
        for (x, y), own, kept, near_edge in zip(middles, sides, inside, edge, strict=True):
            if not kept.any():
                continue
            first, second = rng.choice(names, 2, p=shares)
            eighths = int(rng.integers(0, 5))
            if near_edge and birch:
                second, eighths = birch, int(rng.integers(3, 7))
            end = min(last + int(rng.integers(-40, 90)), place.NOW)
            size = float(rng.uniform(*height))
            for a, b, (kind_a, kind_b) in _spans(first, second, start, end, rng):
                # A stand is cleared when houses come to its middle.
                if not (free := planting.built.free(float(x), float(y), a, b)):
                    continue
                a, b = free
                mask = 0
                for i in np.flatnonzero(kept):
                    if planting.built.taken(*trees_at(x, y, i, own), a, b):
                        continue
                    mask |= 1 << int(i)
                if mask:
                    self.rows.append((round(float(x), 1), round(float(y), 1), round(size, 1), TREES[kind_a] + 8 * TREES[kind_b] + 64 * eighths, mask, round(float(own), 1), a, b))

    def stands(self) -> np.ndarray:
        """Rows of x, y, height, kinds, which trees stand, side, from, to (buildings.write)."""
        return np.array(self.rows, float) if self.rows else np.empty((0, 8))


def trees_at(x: float, y: float, i: int, side: float) -> tuple[float, float]:
    """Where the `i`th tree of a stand stands, before the map moves it by up to a third of the space between trees."""
    return x + ORDER[i, 0] * side / STAND, y + ORDER[i, 1] * side / STAND


def _spans(first: str, second: str, start: int, end: int, rng: np.random.Generator) -> list[tuple[int, int, tuple[str, str]]]:
    """The years of a stand, split where a kind of it is first planted (in_years)."""
    a, b = in_years(first, start, end, rng), in_years(second, start, end, rng)
    cuts = sorted({start, end, *(y for _, y0, y1 in a + b for y in (y0, y1))})
    out = []
    for lo, hi in zip(cuts, cuts[1:], strict=False):
        names = [next((k for k, y0, y1 in spans if y0 <= lo and hi <= y1), None) for spans in (a, b)]
        if hi - lo >= 5 and names[0] and names[1]:
            out.append((lo, hi, (names[0], names[1])))
    return out
