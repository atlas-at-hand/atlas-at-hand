"""The houses of Knossos, of its harbour towns, of Chandax and Candia and of the villages, of which nobody knows each,
so they are estimates (city/quarters.py).

The areas are drawn by hand in content/knossos/geography.yaml, with the share of their lots built on in each year. The
style of an area says what kind of place it is, and the year says what a house looks like: rooms of mud brick on stone
footings under flat roofs in the Bronze Age, houses around a small court in Greek and Roman times, stone houses with
tiles under Venice and the Ottomans. The houses that stood in one of the FIRES became heaps until a new house took the
lot, and the footings of the Bronze Age houses that the excavators cleared lie open since the year they dug.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import FOOTING, ranks

# The years, counted as astronomers do, in which the first palace fell, the houses of the island burned about 1450, the
# palace burned for the last time, the Bronze Age towns were left, Phokas took Chandax, Candia surrendered, the
# earthquake of 1856 struck, the city burned in 1898 and the war came.
FIRES = (-1699, -1449, -1349, -1199, 961, 1669, 1856, 1898, 1941)
# Houses were built anew after each, and when the city changed hands or its people were exchanged.
TURNS = tuple(sorted((*FIRES, -6999, -2599, -1899, -699, -66, 395, 827, 1204, 1462, 1913, 1960)))
# How long the heaps of a burned house stood out where nothing was built on them.
HEAPS = (12, 70)
LOT = 230
# The footings that lie open belong to the houses of these years.
DUG = (-2600, -1100)


def closed(geography: dict) -> shapely.Geometry:
    """The ground that the hand-drawn streets and the squares leave free in every age."""
    return shapely.union_all([place.line(e["points"]).buffer(e["width"] / 2 + 1) for e in geography["streets"]])


def towns(geography: dict, heights: ground.Ground, seed: int = 1878) -> list[Building]:
    """Every town of every age, the heaps of the burned ones and the footings that the excavators cleared."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    for quarter, entry in zip(found, entries, strict=True):
        if not entry.get("exact"):
            quarter.area = rough(quarter.area, 9, 90)
    jobs = [(q, e["style"]) for q, e in zip(found, entries, strict=True) if q.shares.max() > 0]
    SHARED.update(jobs=jobs, closed=closed(geography), heights=heights, here=place.here())
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i][0].area.area)
    try:
        with ProcessPoolExecutor(min(len(jobs), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_town, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = [house for i in range(len(jobs)) for house in done[i]]
    return [*houses, *heaps(houses), *footings(houses, geography["excavated"])]


def _town(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, style = SHARED["jobs"][i]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=1200,
                        lasts=(140, 320), ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=2.4)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    if style == "hut" or start < -2600:
        # The Neolithic village: one or two rooms of mud brick on footings of field stone.
        return Building(scaled(0.55), "mudbrick", rng.uniform(2.4, 3.2), start, end, seed=seed, paved=False)
    if style == "village" and start > 1200:
        # The villages of Crete: rubble and mud, the better houses under tiles.
        own = Building(scaled(0.7), "whitewashed" if throw < 0.5 else "mudbrick", rng.uniform(3.2, 6), start, end, seed=seed, paved=False)
        return roofed(own, 0.4) if throw < 0.75 else own
    if start < -1100:
        # The Minoan town: rooms wall to wall under flat roofs of earth, some of two and three floors.
        return Building(scaled(0.93), "minoan", rng.uniform(3.2, 7.4) if throw < 0.3 else rng.uniform(3, 4.4), start, end, seed=seed)
    if start < -700:
        return Building(scaled(0.9), "mudbrick", rng.uniform(2.8, 3.8), start, end, seed=seed)
    if start < -66:
        # Greek houses around a small court.
        return Building(courtyard(shape, 4.0) if throw < 0.5 else scaled(0.9), "house", rng.uniform(3.4, 5), start, end, seed=seed)
    if start < 395:
        kind = "domus" if throw < 0.35 else "house"
        return roofed(Building(courtyard(shape, 4.5) if throw < 0.6 else scaled(0.92), kind, rng.uniform(3.6, 6.8), start, end, seed=seed), 0.38)
    if start < 1204:
        return roofed(Building(scaled(0.88), "byzantine", rng.uniform(3.4, 6), start, end, seed=seed), 0.42)
    if start < 1669:
        # Candia: houses of stone with arched doors, two or three floors, wall to wall.
        return roofed(Building(scaled(0.95), "venetian", 3.4 * int(rng.integers(2, 4)) + 0.8, start, end, seed=seed), 0.35)
    if start < 1830:
        # Kandiye: the same houses with wooden upper floors and a court.
        own = Building(courtyard(shape, 3.4) if throw < 0.4 else scaled(0.93), "plastered" if throw < 0.6 else "whitewashed",
                       rng.uniform(3.4, 7), start, end, seed=seed)
        return roofed(own, 0.4)
    return roofed(Building(scaled(0.93), "neoclassical" if throw < 0.5 else "plastered", rng.uniform(4, 8.6), start, end, seed=seed), 0.38)


def heaps(houses: list[Building]) -> list[Building]:
    """The houses that a fire or an earthquake ended, as low heaps until a new house took the lot."""
    starts: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        at = b.shape.centroid
        starts.setdefault((round(at.x), round(at.y)), []).append(b.start)
    out = []
    for b in houses:
        if not any(fire - 30 <= b.end <= fire + 62 and b.start < fire - 30 for fire in FIRES):
            continue
        rng, at = np.random.default_rng(b.seed), b.shape.centroid
        end = min([b.end + int(rng.integers(*HEAPS)), *(s for s in starts[(round(at.x), round(at.y))] if s > b.end)])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.9, 1.9), b.end, end, seed=b.seed, paved=False))
    return out


def footings(houses: list[Building], excavated: list[dict]) -> list[Building]:
    """The footings of the Bronze Age houses on the ground that the excavators cleared, from the year they did."""
    areas = [(prep(place.area(e["area"])), place.year(e["from"])) for e in excavated]
    seen, out = set(), []
    for b in houses:
        at = b.shape.centroid
        key = (round(at.x), round(at.y))
        if not DUG[0] < b.start < DUG[1] or key in seen:
            continue
        year = next((year for area, year in areas if area.contains(at)), None)
        if year is not None:
            seen.add(key)
            out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 1.1), "inca", FOOTING, year, place.NOW, seed=b.seed, paved=False))
    return out
