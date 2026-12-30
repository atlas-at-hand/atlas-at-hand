"""The houses of Pergamon before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The areas are drawn by hand in content/pergamon/geography.yaml, with the share of their lots built on in each year. The hill was a town
four times: before the kings, under them, under Rome and again in the 13th century, each time with other houses. Those that stood
in about 262 and in 716 became heaps until a new house took the lot.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# The years in which houses fell in numbers, and how long their heaps stood out: the earthquake and the Goths, and the sack by Maslama.
FALLS = {262: (15, 90), 716: (60, 420)}
# Houses were built anew after each, and when the city changed hands or plan.
TURNS = tuple(sorted((*FALLS, -398, -281, -188, 110, 664, 1170, 1301, 1345, 1922)))
LOT = 220
# Rise over run from which lots fill later, and above which nobody built. The hill was a town on steep ground.
STEEP, CLIFF = 0.3, 0.85
# The middle between Ulu Cami and the market, in metres.
MARKET = (30, -220)


def towns(geography: dict, heights: ground.Ground, closed: BaseGeometry, seed: int = 281) -> list[Building]:
    """Every town of every age, and the heaps of the fallen ones. `closed` is land no lot takes, such as the streets."""
    # An area takes nothing from one of another age. Only the Ottoman town lies on the ground of an older one.
    late = [entry for entry in geography["towns"] if place.year(entry["levels"][0][0]) > 1200]
    early = [entry for entry in geography["towns"] if entry not in late]
    entries = [*early, *late]
    found = [*quarters(early, lot=LOT), *quarters(late, lot=LOT)]
    for quarter in found:
        quarter.area = rough(quarter.area, 6, 90)
    jobs = [(quarter, entry["style"]) for quarter, entry in zip(found, entries, strict=True)]
    SHARED.update(jobs=jobs, closed=closed, heights=heights, here=place.here())
    try:
        with ProcessPoolExecutor(min(len(jobs), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = list(pool.map(_town, range(len(jobs)), [seed + i for i in range(len(jobs))]))
    finally:
        SHARED.clear()
    houses = [house for part in done for house in part]
    return [*houses, *heaps(houses)]


def _town(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, style = SHARED["jobs"][i]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=1300,
                        lasts=(110, 300), ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=2.5)


def ranks(quarter: Quarter, lots: list[shapely.Polygon], rng: np.random.Generator, heights: ground.Ground) -> np.ndarray:
    """A rank for each lot: by chance, higher at the quarter's edge and on steep ground, so those fill last."""
    if not lots:
        return np.empty(0)
    x, y = middles = np.array([p.centroid.coords[0] for p in lots]).T
    away = shapely.distance(quarter.area.boundary, shapely.points(middles.T))
    slope = np.hypot(heights.at(x + 14, y) - heights.at(x - 14, y), heights.at(x, y + 14) - heights.at(x, y - 14)) / 28
    late = np.clip(1 - away / 60, 0, 1) * rng.uniform(0.1, 0.4, len(lots)) + np.clip((slope - STEEP) / (CLIFF - STEEP), 0, 1) * 0.35
    if quarter.years[0] > 1200:
        # Ottoman Bergama grew from the great mosque and the market.
        late += np.hypot(x - MARKET[0], y - MARKET[1]) / 700
    # In even steps, so that a level of a half still means half of the lots.
    order = np.argsort(np.argsort(rng.random(len(lots)) * 0.75 + late))
    return np.where(slope > CLIFF, 2.0, (order + rng.random(len(lots))) / len(lots))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    if start > 1290 and style == "village":
        # Ottoman houses: a ground floor of rubble and a plastered one of wood above it, most of them under tiles.
        two = throw < (0.3 if start < 1700 else 0.6)
        own = Building(scaled(0.8), "whitewashed" if throw < 0.75 else "mudbrick", rng.uniform(5.4, 7.2) if two else rng.uniform(3, 4.2), start, end, seed=seed, paved=False)
        return roofed(own, 0.4) if throw < 0.92 else own
    if start >= 640:
        # Byzantine houses of rubble in clay around small yards.
        own = Building(courtyard(scaled(0.94), 4) if throw < 0.4 else scaled(0.78), "house" if throw < 0.5 else "mudbrick", rng.uniform(2.8, 4.8), start, end, seed=seed, paved=False)
        return roofed(own, 0.38) if throw < 0.8 else own
    if start < -285:
        # Rooms of rubble and mud brick, some under tiles from the 6th century BCE on.
        own = Building(scaled(0.84), "adobe" if throw < 0.35 else "mudbrick", rng.uniform(2.6, 4.4), start, end, seed=seed, paved=False)
        return roofed(own, 0.36) if start > -560 and throw < 0.5 else own
    # Greek and Roman houses around a court, plastered, under tiles, some of two floors where the slope lets the lower one open to the valley.
    kind = "domus" if throw < (0.45 if style == "city" else 0.2) else "house"
    height = rng.uniform(3.8, 6.2) if throw < 0.7 else rng.uniform(6.2, 8.8 if style == "city" else 7.4)
    return roofed(Building(courtyard(scaled(0.96), 5) if throw < (0.75 if style == "city" else 0.55) else scaled(0.92), kind, height, start, end, seed=seed), 0.36)


def heaps(houses: list[Building]) -> list[Building]:
    """The houses that fell in one of the FALLS, as low heaps until earth and grass covered them or a new house took the lot."""
    starts: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        at = b.shape.centroid
        starts.setdefault((round(at.x), round(at.y)), []).append(b.start)
    out = []
    for b in houses:
        fall = next((year for year in FALLS if year - 25 <= b.end <= year + 20 and b.start < year - 25), None)
        if fall is None:
            continue
        rng, at = np.random.default_rng(b.seed), b.shape.centroid
        end = min([b.end + int(rng.integers(*FALLS[fall])), *(s for s in starts[(round(at.x), round(at.y))] if s > b.end)])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.8, 2), b.end, end, seed=b.seed, paved=False))
    return out
