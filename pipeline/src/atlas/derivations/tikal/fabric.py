"""The houses of Tikal, of which nobody knows each here, so they are estimates (city/quarters.py).

Most people of Tikal lived in groups of two to five houses of wood and thatch on low platforms of stone around a small court,
a family in each group. The groups stood on the dry ridges, close together near the centre and thinner outwards, between
gardens, fields and trees, and never in the swamps. The survey of the University of Pennsylvania drew some 3,000
buildings on the 16 square kilometres of the centre, and Webster and others counted 59 a square kilometre 4 to 8 km out.
Neither map is open to copy, nor are the lidar data, so the groups are laid out by chance.

`settled` in content/tikal/geography.yaml gives the groups in each square kilometre of dry land in rings around the
Great Plaza, the share of them lived in by year, and how many of their houses had walls and vaults of stone.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.tikal import relief
from atlas.derivations.tikal.trees import MIDDLE

# A house of wood lasted some generations; after about this many years another one stands on its platform.
LASTS = (90, 220)
# How many houses stand around a court, and how far from its middle, in metres.
HOUSES, COURT = (2, 6), (9.0, 15.0)
# The sizes of a thatched house: length and width.
LONG, WIDE = (7.5, 12.5), (4.2, 5.8)
# The courts are turned a little east of north, as the centre is, give or take so many degrees.
TURN, SPREAD = 8.0, 9.0
# Houses stand on ground at least this dry (relief.dry), and not on slopes steeper than this.
DRY, STEEP = 0.45, 0.32
# Two courts are at least this far apart, in metres.
APART = 52.0


def spans(years: np.ndarray, shares: np.ndarray, rank: float, rng: np.random.Generator) -> list[tuple[int, int]]:
    """The years in which more than `rank` of the groups were lived in."""
    every = np.arange(years[0], years[-1] + 1)
    on = np.interp(every, years, shares) > rank
    edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
    return [(int(every[a]) + int(rng.integers(0, 25)), int(every[min(b, len(every) - 1)]) + int(rng.integers(0, 12)))
            for a, b in zip(edges[::2], edges[1::2], strict=True)]


def courts(rings: list[dict], land: np.ndarray, heights: ground.Ground, closed: BaseGeometry, rng: np.random.Generator,
           middle: tuple[float, float] = MIDDLE) -> list[tuple[float, float, dict]]:
    """The middles of the courts, each with its ring. The rings lie around `middle`."""
    shut, taken, out, inner = prep(closed), set(), [], 0.0
    for ring in rings:
        reach = min(ring["until"], place.HALF * 0.985)
        # The square in which places are drawn stays on the ground, so a ring as wide as the ground takes all of it.
        spare = place.HALF * 0.985 - reach
        at = np.clip(np.subtract(middle, MIDDLE), -spare, spare)
        count = rng.poisson(ring["groups"] * (2 * reach) ** 2 / 1e6 * 1.25)
        x, y = rng.uniform(-reach, reach, (2, count)) + at[:, None]
        away = np.hypot(x - middle[0], y - middle[1])
        ahead, beside = heights.at(x + 15, y) - heights.at(x - 15, y), heights.at(x, y + 15) - heights.at(x, y - 15)
        good = (away >= inner) & (away < ring["until"]) & (relief.sample(land, x, y) > DRY) & (np.hypot(ahead, beside) / 30 < STEEP)
        for a, b in zip(x[good].tolist(), y[good].tolist(), strict=True):
            cell = int(a // APART), int(b // APART)
            if any((cell[0] + i, cell[1] + j) in taken for i, j in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1))) or shut.intersects(shapely.Point(a, b).buffer(20)):
                continue
            taken.add(cell)
            out.append((a, b, ring))
        inner = ring["until"]
    return out


def houses(geography: dict, land: np.ndarray, heights: ground.Ground, closed: BaseGeometry, seed: int = 562,
           middle: tuple[float, float] = MIDDLE) -> tuple[list[Building], list[tuple[float, float, int, int]]]:
    """The houses with their years, and the middle of each court with its first year and its last."""
    rng = np.random.default_rng(seed)
    out, lived = [], []
    for x, y, ring in courts(geography["settled"], land, heights, closed, rng, middle):
        years, shares = np.array([place.year(a) for a, _ in ring["levels"]]), np.array([s for _, s in ring["levels"]], float)
        times = spans(years, shares, rng.random(), rng)
        if not times:
            continue
        lived.append((x, y, times[0][0], times[-1][1]))
        turn = TURN + rng.normal(0, SPREAD)
        gap = rng.uniform(*COURT)
        rich = rng.random() < ring["stone"]
        for k, side in enumerate(rng.permutation(4)[:int(rng.integers(*HOUSES))].tolist()):
            a = np.radians(turn + 90 * side)
            at = x + np.sin(a) * gap + rng.normal(0, 1), y + np.cos(a) * gap + rng.normal(0, 1)
            # A house looks into its court. Later ones came as the family grew.
            shape = shapely.geometry.polygon.orient(place.rectangle(*at, rng.uniform(*LONG), rng.uniform(*WIDE), turn + 90 * side + 180))
            for first, last in times:
                start = first + (int(rng.integers(20, 90)) if k > 1 else 0)
                while last - start >= 10:
                    until = last if last - start < LASTS[1] else start + int(rng.integers(*LASTS))
                    out.append(house(shape, start, min(until, last), rich and start > 250 and k < 2, rng))
                    start = until
    return out, lived


def house(shape: shapely.Polygon, start: int, end: int, stone: bool, rng: np.random.Generator) -> Building:
    """A house of poles and mud under a steep roof of palm leaves, or one of stone with vaults under a flat roof."""
    seed = int(rng.integers(1, 32000))
    if stone:
        return Building(shape, "adobe", rng.uniform(3.8, 4.8), start, end, seed=seed, paved=False)
    return roofed(Building(shape, "kayabuki", rng.uniform(2.3, 2.9), start, end, seed=seed, paved=False), 1.15)
