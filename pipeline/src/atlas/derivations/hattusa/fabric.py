"""The houses of Hattusa and its villages before today's, of which nobody knows each, so they are estimates
(city/quarters.py).

The areas are drawn by hand in content/hattusa/geography.yaml, with the share of their lots built on in each year. Areas
may not overlap, so each holds every age of its own. A lot near a quarter's edge, or on a steep slope, is built on only when the quarter is full, so the towns thin
out at their edges and keep off the cliffs. Houses were of mud brick on footings of stone under flat roofs of earth in
every age until the 20th century. When Anitta burned the town about 1700 BCE and when the city burned about 1180 BCE, the
houses that stood became heaps of burned brick, until grass covered them or a new house took the lot. Where the excavators cleared a quarter, its footings lie open from then on.

The villages after the empire are one earlier house before each of today's village houses outside the old city, from a
year drawn for each square kilometre, as Angkor's are.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.cairo.fabric import on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# Anitta's destruction, Hattusili's new capital, the burning and the end of the empire, the Phrygians, the Galatians, the
# Byzantines and the Turks: houses changed with each.
TURNS = (-1700, -1650, -1180, -800, -275, 400, 700, 1100)
# The year the city burned, the year Anitta burned the town before it, and how long the heaps of burned brick stood out
# before the grass took them.
BURNED, ANITTA, HEAPS = -1180, -1700, (50, 160)
# From this far from its edge, in metres, a quarter's lots are built on in turn with the others: at most EDGE, and less in
# a small quarter, a third of the side of a square as large as it.
EDGE = 110.0
# Ground steeper than this, as rise over run, is built on only when a quarter is full, and steeper than CLIFF never.
STEEP, CLIFF = 0.22, 0.45
# Lots of the excavated quarters keep footings this high, of grey stone.
FOOTING = 0.9


def towns(geography: dict, dry: Dry, closed: BaseGeometry, heights: ground.Ground, seed: int = 1650) -> list[Building]:
    """Every quarter of every age, the heaps of the burned city and the footings that the excavators cleared."""
    entries = geography["towns"]
    found = quarters(entries, lot=260)
    for quarter, entry in zip(found, entries, strict=True):
        if not entry.get("exact"):
            quarter.area = rough(quarter.area, 22, 140)
    styles = {e["name"]: e["style"] for e in entries}
    SHARED.update(found=found, closed=closed, styles=styles, heights=heights, here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = on_land([house for i in range(len(found)) for house in done[i]], dry)
    return [*houses, *heaps(houses), *footings(houses, geography["excavated"])]


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=260, block=1400,
                        ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=2.5)


def ranks(quarter: Quarter, lots: list[shapely.Polygon], rng: np.random.Generator, heights: ground.Ground) -> np.ndarray:
    """A rank for each lot: by chance, higher near the quarter's edge and on steep ground, so those fill last."""
    if not lots:
        return np.empty(0)
    middles = np.array([p.centroid.coords[0] for p in lots])
    edge = quarter.area.boundary
    away = shapely.distance(edge, shapely.points(middles))
    near_edge = np.clip(1 - away / min(EDGE, np.sqrt(quarter.area.area) / 3), 0, 1)
    step = 12.0
    x, y = middles.T
    dx = (heights.at(x + step, y) - heights.at(x - step, y)) / (2 * step)
    dy = (heights.at(x, y + step) - heights.at(x, y - step)) / (2 * step)
    slope = np.hypot(dx, dy)
    steep = np.clip((slope - STEEP) / (CLIFF - STEEP), 0, 1)
    rank = rng.random(len(lots)) * 0.75 + near_edge * rng.uniform(0.25, 0.6, len(lots)) + steep * 0.6
    return np.where(slope > CLIFF, 2.0, np.clip(rank, 0, 0.995))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "farmstead" or start < -2000:
        # Small houses of the first villages and of the Hattian town: one or two rooms of mud brick.
        small = shapely.affinity.scale(shape, 0.7, 0.7)
        return Building(small, "mudbrick", rng.uniform(2.6, 3.6), start, end, seed=seed)
    if start < BURNED + 1:
        # Houses of the Assyrian merchants' time and of the Hittite city: rooms around a yard, of mud brick and timber on
        # footings of stone, under flat roofs, many with an upper floor. Some were plastered white.
        kind = "adobe" if throw < 0.15 else "mudbrick"
        return Building(courtyard(shape, 4.0) if throw < 0.5 else shape, kind, rng.uniform(3.4, 6.8), start, end, seed=seed)
    if start < -275:
        # Phrygian houses of rubble and mud brick, one storey.
        return Building(shapely.affinity.scale(shape, 0.8, 0.8), "mudbrick", rng.uniform(2.8, 4.2), start, end, seed=seed)
    if start < 1100:
        # Houses of the Galatian, Roman and Byzantine villages, of rubble stone, some under tiles.
        own = Building(shapely.affinity.scale(shape, 0.8, 0.8), "house" if throw < 0.4 else "mudbrick", rng.uniform(3, 4.5), start, end, seed=seed)
        return roofed(own, 0.4) if own.kind == "house" else own
    return Building(shape, "mudbrick", rng.uniform(3, 4.4), start, end, seed=seed)


def heaps(houses: list[Building]) -> list[Building]:
    """The houses that stood when the town or the city burned, as low heaps of burned brick until grass covered them, or
    until a new house took the lot."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        middle = b.shape.centroid
        later.setdefault((round(middle.x), round(middle.y)), []).append(b.start)
    out = []
    for b in houses:
        if any(fire - 30 <= b.end <= fire + 10 and b.start < fire - 30 for fire in (ANITTA, BURNED)):
            rng = np.random.default_rng(b.seed)
            middle = b.shape.centroid
            end = min([b.end + int(rng.integers(*HEAPS)), *(s for s in later[(round(middle.x), round(middle.y))] if s > b.end)])
            if end - b.end >= 5:
                out.append(Building(b.shape, "ruin", rng.uniform(1.0, 2.2), b.end, end, seed=b.seed, paved=False))
    return out


def footings(houses: list[Building], excavated: list[dict], ages: tuple[int, int] = (ANITTA, BURNED + 1)) -> list[Building]:
    """The footings of the houses begun between two years, here the Hittites', on the lots that the excavators cleared, from the
    year they did."""
    areas = [(prep(place.area(e["area"])), place.year(e["from"])) for e in excavated]
    seen, out = set(), []
    for b in houses:
        if not (ages[0] < b.start < ages[1]):
            continue
        middle = b.shape.centroid
        key = (round(middle.x), round(middle.y))
        if key in seen:
            continue
        for area, year in areas:
            if area.contains(middle):
                seen.add(key)
                outer = shapely.Polygon(b.shape.exterior)
                out.append(Building(courtyard(outer, 1.1), "inca", FOOTING, year, place.NOW, seed=b.seed, paved=False))
                break
    return out


def villages(standing: list[Building], site: BaseGeometry, geography: dict, seed: int = 1834) -> list[Building]:
    """An earlier house of mud brick before many of today's houses outside the old city, from a year drawn for each square
    kilometre, until today's house took its place. The old village of Boğazköy, inside `geography["village"]`, is older."""
    rng = np.random.default_rng(seed)
    core = prep(place.area(geography["village"]["area"]))
    first, last = (place.year(y) for y in geography["village"]["years"])
    cells: dict[tuple[int, int], int] = {}
    out = []
    shapely.prepare(site)
    for b in standing:
        middle = b.shape.centroid
        if b.start < 1930 or site.contains(middle) or b.kind in ("mosque", "farm") or rng.random() > 0.7:
            continue
        cell = (int(middle.x // 1000), int(middle.y // 1000))
        if cell not in cells:
            cells[cell] = int(rng.integers(first, last))
        start = int(rng.integers(first - 40, first + 60)) if core.contains(middle) else cells[cell] + int(rng.integers(0, 60))
        if b.start - start < 20:
            continue
        shape = shapely.affinity.scale(b.shape, 0.85, 0.85)
        out.append(Building(shape, "mudbrick", rng.uniform(3, 4.2), start, b.start, seed=int(rng.integers(1, 32000))))
    return out
