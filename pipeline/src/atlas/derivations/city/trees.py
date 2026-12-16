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


def scatter(shape, count: int, rng: np.random.Generator) -> np.ndarray:
    x0, y0, x1, y1 = shape.bounds
    tries = rng.uniform((x0, y0), (x1, y1), (int(count * max(1.0, (x1 - x0) * (y1 - y0) / max(shape.area, 1)) * 1.1) + 1, 2))
    return tries[shapely.contains_xy(shape, tries[:, 0], tries[:, 1])][:count]


class Planting:
    """Collects the trees of a city. Each stands in the longest part of its years in which no house needs its place."""

    def __init__(self, water, buildings: list[Building], seed: int = 7):
        self.rng = np.random.default_rng(seed)
        self.built = Built(buildings)
        self.water = shapely.prepared.prep(water.buffer(3))
        self.rows: list[tuple] = []

    def add(self, x: float, y: float, height: float, kind: str, start: int, end: int) -> None:
        if max(abs(x), abs(y)) > place.HALF * 0.97 or self.water.contains(shapely.Point(x, y)):
            return
        if span := self.built.free(x, y, start, end):
            self.rows.append((round(x, 1), round(y, 1), round(height, 1), TREES[kind], *span))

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
