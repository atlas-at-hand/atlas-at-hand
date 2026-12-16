"""Trees: today's parks, woods and avenues, gardens of the ancient city, and the country around it in every age.

Their places are drawn by chance inside the mapped land. The country's trees before today are an estimate.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.rome import place
from atlas.derivations.rome.buildings import TREES, Building
from atlas.derivations.rome.fabric import outlines

CELL = 12.0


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


def plant(green: list, avenues: list, geography: dict, river, buildings: list[Building], seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    built = Built(buildings)
    water = shapely.prepared.prep(river.buffer(3))
    rows: list[tuple] = []

    def add(x: float, y: float, height: float, kind: str, start: int, end: int) -> None:
        if max(abs(x), abs(y)) > place.HALF * 0.97 or water.contains(shapely.Point(x, y)):
            return
        if span := built.free(x, y, start, end):
            rows.append((round(x, 1), round(y, 1), round(height, 1), TREES[kind], *span))

    for shape, dense in green:
        near = float(np.hypot(*shape.centroid.coords[0])) < 6000
        for x, y in scatter(shape, int(shape.area / (dense if near else dense * 2.2)), rng):
            kind = rng.choice(["round", "pine", "cypress"], p=[0.62, 0.30, 0.08])
            add(x, y, rng.uniform(13, 22) if kind == "pine" else rng.uniform(8, 16), kind, 1890, place.NOW)
    for line, start in avenues:
        for at in np.arange(6, line.length, 13.0):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            for side in (-1, 1):
                add(p.x - dy * 8 * side, p.y + dx * 8 * side, rng.uniform(9, 15), "round", start, place.NOW)
    for garden in geography["gardens"]:
        if garden["name"].startswith("Open"):
            continue
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        # Nero's park lasted a few years, so its trees came at once and went with it.
        brief = last - first < 30
        for x, y in scatter(shape, int(shape.area / (140 if brief else 260)), rng):
            kind = rng.choice(["pine", "cypress", "round"], p=[0.4, 0.35, 0.25])
            add(x, y, rng.uniform(9, 19), kind, first + (1 if brief else int(rng.integers(0, 25))), last + (0 if brief else int(rng.integers(0, 150))))
    # Courts and small gardens between the houses of the ancient city.
    city = outlines(geography["growth"])[-1][1]
    for x, y in scatter(city, 14_000, rng):
        kind = rng.choice(["round", "olive", "cypress", "pine"], p=[0.55, 0.15, 0.2, 0.1])
        add(x, y, rng.uniform(5, 11), kind, int(rng.integers(-500, 50)), int(rng.integers(420, 700)))
    # The country: groups of trees, thicker before the fields and after the city shrank.
    groups = rng.uniform(-place.HALF, place.HALF, (2600, 2))
    for i, (x, y) in enumerate(groups):
        early = i % 3 == 0
        for dx, dy in rng.normal(0, 45, (int(rng.integers(5, 16)), 2)):
            kind = rng.choice(["round", "olive", "pine", "cypress"], p=[0.62, 0.24, 0.08, 0.06])
            start, end = (-1100, int(rng.integers(-500, 0))) if early else (int(rng.integers(-1050, 100)), 1950)
            add(x + dx, y + dy, rng.uniform(5, 13) if kind != "olive" else rng.uniform(4, 6.5), kind, start, end)
    # Vineyards and villas filled the empty part inside the walls.
    inside = shapely.Point(700, -200).buffer(2300)
    for x, y in scatter(inside, 5200, rng):
        kind = rng.choice(["round", "olive", "pine", "cypress"], p=[0.5, 0.25, 0.1, 0.15])
        add(x, y, rng.uniform(5, 12), kind, int(rng.integers(560, 800)), int(rng.integers(1860, 1880)))
    return np.array(rows, float) if rows else np.empty((0, 6))
