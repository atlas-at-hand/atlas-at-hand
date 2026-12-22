"""The houses and tents of Petra and the villages around it before today's, of which nobody knows each, so they are estimates
(city/quarters.py).

The areas are drawn by hand in content/petra/geography.yaml, with the share of their lots built on in each year. Areas may not
overlap, so each holds every age of its own. A lot near a quarter's edge, or on a steep slope, is taken only when the quarter is full
(hattusa/fabric.py), so the town keeps to the floor and the terraces of the basin.

The stones of a house stay when it falls. Those that stood in the earthquake of 363, or later, lie as low heaps from then on, thinner with
the centuries, as the slopes of Petra are strewn with them today. Tents leave nothing.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import ranks

# When many houses changed at once: the first houses of stone beside the tents, the great building of Aretas IV, the annexation by Rome,
# the earthquakes of 363 and 551.
TURNS = (-100, 1, 106, 363, 551)
QUAKE = 363
# From this year the tents of the Bedul stand in the ruins.
BEDUL = 1700
# The share of fallen houses whose stones still lie there today, and how long the others' lasted.
LASTING, HEAPS = 0.55, (80, 700)
# Which houses' stones lie where they fell: from the first houses of the city to the end of the villages of the Middle Ages.
FALLEN = (-400, 1500)


def towns(geography: dict, closed: BaseGeometry, heights: ground.Ground, seed: int = 106) -> list[Building]:
    """Every quarter of every age, and the stones of the houses that fell."""
    entries = geography["towns"]
    found = quarters(entries, lot=230)
    SHARED.update(found=found, closed=closed, styles={e["name"]: e["style"] for e in entries}, heights=heights, here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = [house for i in range(len(found)) for house in done[i]]
    return [*houses, *heaps(houses)]


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=entry_lot(style), block=1500,
                        ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=2.5)


def entry_lot(style: str) -> int:
    """Square metres of a lot: rooms of the first villages stand close, houses of the city have courts, and tents stand apart."""
    return {"neolithic": 70, "tents": 420, "edomite": 110, "village": 130}.get(style, 260)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    # In the city the first Nabataeans camp, some of their grandchildren still do, and long after them the Bedul.
    if style == "tents" or (style == "city" and (start < -100 and throw < 0.75 or start < 0 and throw < 0.3 or start >= BEDUL)):
        return Building(tent(shape, rng), "tent", rng.uniform(1.9, 2.5), start, end, seed=seed, paved=False)
    if style == "neolithic":
        # Round huts sunk in the ground at first, then houses with corners, of stone slabs under roofs of beams and earth.
        if start < -6650:
            return Building(shape.centroid.buffer(rng.uniform(2.0, 3.2), 3), "mudbrick", rng.uniform(1.8, 2.4), start, end, seed=seed, paved=False)
        return Building(shapely.affinity.scale(shape, 0.85, 0.85), "mudbrick", rng.uniform(2.4, 3.4), start, end, seed=seed, paved=False)
    if style == "edomite":
        # Long rooms side by side, of slabs of the hill's own stone.
        return Building(shapely.affinity.scale(shape, 0.9, 0.9), "nabataean", rng.uniform(2.3, 3.0), start, end, seed=seed, paved=False)
    if style == "village":
        return Building(shapely.affinity.scale(shape, 0.85, 0.85), "mudbrick", rng.uniform(2.8, 3.8), start, end, seed=seed, paved=False)
    # Houses of the city: rooms of dressed stone around a court paved with slabs, some with an upper floor.
    tall = rng.uniform(5.6, 7.6) if throw > 0.72 and 1 <= start < QUAKE else rng.uniform(3.2, 4.6)
    if start >= QUAKE:
        # Smaller houses, often in the ruins of older ones.
        return Building(shapely.affinity.scale(shape, 0.75, 0.75), "nabataean", rng.uniform(2.8, 3.8), start, end, seed=seed)
    return Building(courtyard(shape, 4.0) if throw > 0.35 else shape, "nabataean", tall, start, end, seed=seed)


def tent(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """A long tent of goat hair on its lot, open to the east, away from the west wind."""
    long, deep = rng.uniform(8, 15), rng.uniform(3.6, 4.6)
    middle = shape.centroid
    return place.rectangle(middle.x + rng.uniform(-3, 3), middle.y + rng.uniform(-3, 3), long, deep, 90 + rng.normal(0, 14))


def heaps(houses: list[Building]) -> list[Building]:
    """The stones of the houses that fell, until a new house took their lot or the slopes buried them."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        middle = b.shape.centroid
        later.setdefault((round(middle.x), round(middle.y)), []).append(b.start)
    out = []
    for b in houses:
        if b.kind != "nabataean" or not FALLEN[0] <= b.end <= FALLEN[1]:
            continue
        rng = np.random.default_rng(b.seed)
        middle = b.shape.centroid
        end = place.NOW if rng.random() < LASTING else b.end + int(rng.integers(*HEAPS))
        end = min([end, *(s for s in later[(round(middle.x), round(middle.y))] if s >= b.end)])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "nabataean", rng.uniform(0.6, 1.5), b.end, end, seed=b.seed, paved=False))
    return out


def villages(standing: list[Building], site: BaseGeometry, geography: dict, seed: int = 1812) -> list[Building]:
    """An earlier house of stone and earth before some of today's houses in the villages of the high land, until today's took its place."""
    rng = np.random.default_rng(seed)
    out = []
    for village in geography["villages"]:
        area, (first, last) = prep(place.area(village["area"])), (place.year(y) for y in village["years"])
        for b in standing:
            middle = b.shape.centroid
            if not area.contains(middle) or site.contains(middle) or b.start < 1930 or rng.random() > village.get("share", 0.6):
                continue
            start = int(rng.integers(first, last))
            if b.start - start >= 20:
                shape = shapely.affinity.scale(b.shape, 0.8, 0.8)
                out.append(Building(shape, "mudbrick", rng.uniform(2.8, 3.8), start, b.start, seed=int(rng.integers(1, 32000)), paved=False))
    return out
