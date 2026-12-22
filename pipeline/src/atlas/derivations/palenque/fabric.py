"""The houses of Palenque, of which nobody knows each here, so they are estimates.

The Palenque Mapping Project (Barnhart 2001) counted 1,481 buildings on the 2.2 square kilometres of the shelf, in some
thirty groups between the streams. Its map is not free to copy, but its counts are published. So each group of
`settled` in content/palenque/geography.yaml has a middle, a reach and its number of buildings, and is filled with courts
of two to five houses until the number is reached. Around the shelf the land was thinly settled (`rural`): the project expected
10 to 20 buildings a square kilometre there. In the centuries after the city a few hamlets of the Chol are drawn in the
same way, and then the farms and ranches of the plain.

The town that was founded in 1567 is laid out by lots (city/quarters.py) until today's outlines take over.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import ground, place, quarters
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.tikal import fabric as tikal

# The courts are turned east of north as the centre is, give or take so many degrees.
TURN, SPREAD = 19.0, 11.0
# Two courts are at least this far apart, in metres, and houses stand on no slope steeper than this.
APART, STEEP = 33.0, 0.5
# A house of the town leaves this share of its lot open.
WALLS = 0.52


def court(x: float, y: float, houses: int, times: list[tuple[int, int]], stone: bool, rng: np.random.Generator) -> list[Building]:
    """Houses around a yard, each looking into it. The later ones came as the family grew."""
    out = []
    turn, gap = TURN + rng.normal(0, SPREAD), rng.uniform(8.5, 12.5)
    for k in range(houses):
        side = [0, 2, 1, 3, 0][k]
        a = np.radians(turn + 90 * side)
        out_ = gap + (9.5 if k == 4 else 0)
        at = x + np.sin(a) * out_ + rng.normal(0, 0.8), y + np.cos(a) * out_ + rng.normal(0, 0.8)
        shape = shapely.geometry.polygon.orient(place.rectangle(*at, rng.uniform(*tikal.LONG), rng.uniform(*tikal.WIDE), turn + 90 * side + 180))
        for first, last in times:
            start = first + (int(rng.integers(10, 60)) if k > 1 else 0)
            while last - start >= 10:
                until = last if last - start < tikal.LASTS[1] else start + int(rng.integers(*tikal.LASTS))
                out.append(tikal.house(shape, start, min(until, last), stone and start > 400 and k < 2, rng))
                start = until
    return out


def _steep(heights: ground.Ground, x: float, y: float) -> float:
    a, b, c, d = heights.at(np.array([x + 12, x - 12, x, x]), np.array([y, y, y + 12, y - 12]))
    return float(np.hypot(a - b, c - d) / 24)


def houses(geography: dict, heights: ground.Ground, closed: BaseGeometry, seed: int = 1481) -> tuple[list[Building], list[tuple[float, float, int, int]]]:
    """The houses with their years, and the middle of each court with its first year and its last."""
    rng = np.random.default_rng(seed)
    out, lived, taken = [], [], []
    shut = prep(closed)

    def free(x: float, y: float, apart: float) -> bool:
        return not any(abs(x - a) < apart and abs(y - b) < apart for a, b in taken) and not shut.intersects(shapely.Point(x, y).buffer(15)) and _steep(heights, x, y) < STEEP

    def settle(x: float, y: float, entry: dict, count: int) -> None:
        years, shares = np.array([place.year(a) for a, _ in entry["levels"]]), np.array([s for _, s in entry["levels"]], float)
        taken.append((x, y))
        times = tikal.spans(years, shares, rng.random(), rng)
        if times:
            lived.append((x, y, times[0][0], times[-1][1]))
            out.extend(court(x, y, count, times, bool(rng.random() < entry.get("stone", 0)), rng))

    levels = geography["ages"]
    for group in geography["settled"]:
        cx, cy = place.spot(group["at"])
        left, apart = group["houses"], APART
        # A group that finds no more room moves its courts a little closer.
        for tried in range(9000):
            if left < 2:
                break
            if tried % 1500 == 1499:
                apart *= 0.92
            a, far = rng.uniform(0, 2 * np.pi), group["reach"] * float(np.sqrt(rng.random()))
            x, y = float(cx + np.cos(a) * far), float(cy + np.sin(a) * far)
            if free(x, y, apart):
                count = min(int(rng.integers(2, 6)), left)
                left -= count
                settle(x, y, {"levels": levels[group["age"]], "stone": group.get("stone", 0.12)}, count)
    for ring in geography["rural"]:
        inner, outer = ring["from"], min(ring["until"], place.HALF * 0.97)
        cx, cy = place.spot(ring["at"])
        for _ in range(int(rng.poisson(ring["groups"] * np.pi * (outer**2 - inner**2) / 1e6))):
            a, far = rng.uniform(0, 2 * np.pi), float(np.sqrt(rng.uniform(inner**2, outer**2)))
            x, y = float(cx + np.cos(a) * far), float(cy + np.sin(a) * far)
            if max(abs(x), abs(y)) < place.HALF * 0.97 and free(x, y, 60):
                settle(x, y, ring, int(rng.integers(2, 5)))
    return out, lived


def town(geography: dict, closed: BaseGeometry, seed: int = 1567) -> list[Building]:
    """The houses of the town of 1567 and after: poles, mud and palm leaves, and walls of brick or block under tin in the 20th century."""
    rng = np.random.default_rng(seed)

    def build(_quarter, lot: shapely.Polygon, start: int, end: int, own: np.random.Generator) -> Building:
        corners = quarters.shapely.minimum_rotated_rectangle(lot)
        shape = shapely.affinity.scale(corners, WALLS, WALLS)
        seed_ = int(own.integers(1, 32000))
        if start < 1925:
            return roofed(Building(shape, "kayabuki", float(own.uniform(2.3, 2.9)), start, end, seed=seed_), 1.0)
        return roofed(Building(shape, "jutaku", float(own.uniform(2.7, 3.4)), start, end, seed=seed_), 0.5)

    found = quarters.quarters(geography["towns"])
    return quarters.laid_out(found, closed, [], build, turns=(1925,), rng=rng, lot=600, block=5200, lasts=(45, 110), gap=8)
