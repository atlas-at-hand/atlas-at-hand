"""The houses of Angkor before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Lidar showed that medieval Angkor was a city of wooden houses on low earth mounds, each beside a small pond, spread over
the plain between the temples, the embankments and the canals (Evans and others 2013). Inside the enclosures of Angkor
Wat and Angkor Thom the mounds and ponds lie on a grid of embankments, and outside them they cluster along embankments
and around the local temples' ponds. Zhou Daguan, who lived there in 1296 and 1297, says that only the palace, the
temples and the houses of the great had roofs of tiles, and everyone else's were thatched.

`settled` in content/angkor/geography.yaml gives the zones of the medieval city: their outline, how the mounds lie
(`grid`, with the side of a block and its turn, or `scatter`, with groups of houses per square kilometre), and what
share of them was lived on in each year. After the court left in the 15th century the zones empty, and the villages
take over: every house of today that satellites saw in a village by 1990 has a wooden house before it, from a year
that each square kilometre draws on its own.
"""

from __future__ import annotations

import zlib

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth

# A house of wood lasted a few decades: after about this many years another one stands on its mound.
LASTS = (120, 260)
# Ponds of the medieval houses silt up after the zone empties; years are rounded to this many, so that few pictures of
# the water are needed.
ROUND = 100
# How many houses a mound or a group holds, and how far from its middle they stand, in metres.
HOUSES, SPREAD = (1, 4), 16.0
# The sizes of a house on posts: length and width, in metres.
LONG, WIDE = (7.0, 12.0), (4.5, 6.5)
# Villages before today's houses: the years between which each square kilometre was first settled again after the court
# left (the most likely in the middle), and how many of today's houses had one before them.
VILLAGES, BEFORE = (1450, 1750, 1940), 0.7
# Today's houses that satellites saw by this year stood in a village, or in the town.
SEEN_BY = 1990


def _rounded(year: int, up: bool = False) -> int:
    return int((year + (ROUND - 1 if up else 0)) // ROUND * ROUND)


def _box(x: float, y: float, turn: float, long: float, wide: float) -> shapely.Polygon:
    return shapely.geometry.polygon.orient(place.rectangle(x, y, wide, long, turn))


def stilt(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, tiled: float = 0.1) -> Building:
    """A house of wood on posts under a steep roof of thatch, or of tiles for the great."""
    seed = int(rng.integers(1, 32000))
    if rng.random() < tiled:
        return roofed(Building(shape, "shinden", rng.uniform(5.5, 7.0), start, end, seed=seed, paved=False), 0.95)
    return roofed(Building(shape, "kayabuki", rng.uniform(4.2, 5.6), start, end, seed=seed, paved=False), 0.9)


class Zone:
    def __init__(self, entry: dict):
        self.name = entry["name"]
        self.area = place.area(entry["area"])
        self.years = np.array([place.year(y) for y, _ in entry["levels"]])
        self.shares = np.array([s for _, s in entry["levels"]], float)
        self.entry = entry

    def spans(self, rank: float, rng: np.random.Generator) -> list[tuple[int, int]]:
        """The years in which more than `rank` of the zone's mounds were lived on."""
        every = np.arange(self.years[0], self.years[-1] + 1)
        on = np.interp(every, self.years, self.shares) > rank
        edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
        return [(int(every[a]) + int(rng.integers(0, 10)), int(every[min(b, len(every) - 1)]) + int(rng.integers(0, 10))) for a, b in zip(edges[::2], edges[1::2], strict=True)]


def _mounds(zone: Zone, closed, rng: np.random.Generator) -> list[tuple[float, float, float, tuple[float, float] | None]]:
    """The middles of the zone's mounds, each with the turn of its houses, and the middle of its pond if it has one."""
    entry, out = zone.entry, []
    x0, y0, x1, y1 = zone.area.bounds
    inside = prep(zone.area)
    if entry["pattern"] == "grid":
        side, turn = entry["block"], entry.get("turn", 0.0)
        a = np.radians(turn)
        u, v = np.array([np.cos(a), -np.sin(a)]), np.array([np.sin(a), np.cos(a)])
        middle = np.array(zone.area.centroid.coords[0])
        reach = np.hypot(x1 - x0, y1 - y0) / 2 + side
        for i in np.arange(-reach, reach, side):
            for j in np.arange(-reach, reach, side):
                corner = middle + u * i + v * j
                # In each block a pond, and mounds around it, as many as the zone gives.
                pond = corner + u * side * rng.uniform(0.3, 0.7) + v * side * rng.uniform(0.3, 0.7)
                if not inside.contains(shapely.Point(*pond)):
                    continue
                for _ in range(int(rng.integers(*entry.get("mounds", (2, 5))))):
                    at = corner + u * side * rng.uniform(0.12, 0.88) + v * side * rng.uniform(0.12, 0.88)
                    if np.hypot(*(at - pond)) > 22 and inside.contains(shapely.Point(*at)):
                        out.append((float(at[0]), float(at[1]), turn + rng.normal(0, 4), None))
                out.append((float(pond[0]), float(pond[1]), turn, (float(pond[0]), float(pond[1]))))
    else:
        count = int(zone.area.area / 1e6 * entry["groups"])
        for x, y in rng.uniform((x0, y0), (x1, y1), (int(count * (x1 - x0) * (y1 - y0) / max(zone.area.area, 1)) + 1, 2)):
            if inside.contains(shapely.Point(x, y)):
                turn = rng.normal(0, 6)
                out.append((x, y, turn, (x + rng.uniform(-30, 30), y + rng.uniform(-30, 30))))
    return [m for m in out if not closed.contains(shapely.Point(m[0], m[1]))]


def medieval(geography: dict, closed: BaseGeometry, seed: int = 1296) -> tuple[list[Building], list[tuple[BaseGeometry, int, int]], list[tuple[float, float, int, int]]]:
    """The houses of the medieval zones, the ponds beside them with their years, and where trees stood in their gardens."""
    rng = np.random.default_rng(seed)
    closed = prep(closed)
    houses, ponds, gardens = [], [], []
    before: BaseGeometry = shapely.Polygon()
    for entry in geography["settled"]:
        zone = Zone(entry)
        # What two zones share belongs to the first.
        zone.area, before = zone.area.difference(before), before.union(zone.area)
        tiled = entry.get("tiled", 0.05)
        for x, y, turn, pond in _mounds(zone, closed, rng):
            # The houses of a mound or a group are lived in together, and empty together.
            rank = rng.random()
            spans = zone.spans(rank, rng)
            if not spans:
                continue
            if pond is not None:
                px, py = pond
                size = rng.uniform(18, 34), rng.uniform(16, 26)
                shape = _box(px, py, turn, *size)
                if not closed.intersects(shape):
                    ponds.append((shape, _rounded(spans[0][0]), _rounded(max(e for _, e in spans) + int(rng.integers(50, 250)), up=True)))
                if entry["pattern"] == "grid":
                    continue
            for k in range(int(rng.integers(*HOUSES))):
                hx, hy = x + rng.normal(0, SPREAD), y + rng.normal(0, SPREAD)
                shape = _box(hx, hy, turn + rng.choice((0, 90)), rng.uniform(*LONG), rng.uniform(*WIDE))
                if closed.intersects(shape):
                    continue
                for start, end in spans:
                    while end - start >= 10:
                        until = end if end - start < LASTS[1] else start + int(rng.integers(*LASTS))
                        houses.append(stilt(shape, start, min(until, end), rng, tiled))
                        start = until
                if k == 0:
                    first, last = spans[0][0], spans[-1][1]
                    gardens += [(hx + rng.normal(0, 14), hy + rng.normal(0, 14), first, last + int(rng.integers(0, 60))) for _ in range(int(rng.integers(1, 4)))]
    # No house stands in a pond.
    water = shapely.STRtree([shape for shape, _, _ in ponds])
    wet = set(water.query([h.shape for h in houses], predicate="intersects")[0].tolist()) if ponds else set()
    return [h for i, h in enumerate(houses) if i not in wet], ponds, gardens


def villages(standing: list[Building], geography: dict, seed: int = 1907) -> list[Building]:
    """Wooden houses on posts before today's houses that satellites saw by 1990, in the villages and the old town."""
    rng = np.random.default_rng(seed)
    town = Growth(geography["town"], np.random.default_rng(seed + 1), before=60)
    starts: dict[tuple[int, int], int] = {}
    out = []
    for b in standing:
        if b.start > SEEN_BY or b.shape.area > 220 or b.kind not in ("kayabuki", "shinden", "mokuzo", "jutaku", "plastered", "flats") or rng.random() > BEFORE:
            continue
        at = b.shape.centroid
        first = town.year(at)
        if first is None:
            cell = (int(at.x // 1000), int(at.y // 1000))
            if cell not in starts:
                starts[cell] = int(np.random.default_rng(zlib.crc32(repr(cell).encode())).triangular(*VILLAGES))
            first = starts[cell] + int(rng.integers(0, 40))
        start, end = first, b.start
        while end - start >= 12:
            until = end if end - start < LASTS[1] else start + int(rng.integers(*LASTS))
            out.append(stilt(b.shape, start, min(until, end), rng, 0.15 if start > 1900 else 0.03))
            start = until
    return out
