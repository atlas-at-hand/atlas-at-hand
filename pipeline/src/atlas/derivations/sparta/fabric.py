"""The houses of Sparta's valley before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The areas are drawn by hand in content/sparta/geography.yaml, with the share of their lots built on in each year. Classical
Sparta was a group of villages, so there the lots fill in hamlets with gardens and fields between them. Mystras stands on a
slope so steep that its houses are tall and narrow. The earthquake of 464 BCE left heaps, and so did the fires of the palaces.
Of the houses of Mystras that Ibrahim's army burned in 1825 many stand to this day without a roof.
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
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import ranks as by_edge

# Houses were built anew after fires, the earthquake, wars and new lords. Years are counted as astronomers do.
QUAKE, BURNED = -463, 1825
TURNS = (-1699, -1409, -1289, -1199, -1049, -463, -206, -29, 268, 396, 640, 880, 1262, 1464, BURNED, 1834, 1900)
# The years in which fire or the earthquake took a place, each with how long after it a house of the estimate may
# end and still count as fallen then, and the box it holds for (west, south, east, north). Most of Mystras outlived the plunder of 1770.
TOWN, RIDGE, PALACE = (-1600, -4100, 1300, 2400), (2000, -100, 2500, 500), (4000, -9900, 4600, -9400)
FALLS = ((-1209, 62, RIDGE), (-1289, 62, PALACE), (-1199, 62, PALACE), (QUAKE, 62, TOWN), (396, 62, TOWN), (1770, 8, (-5800, 500, -4500, 1250)))
HEAPS = (8, 45)
LOT = 200
# Country houses of the valley: those of the estates that helots worked, the farms of the Hellenistic and Roman valley, a few of the Middle Ages
# and those of the Ottoman centuries, each with the years in which they began and ended, how many, and the length of their sides.
FARMS = (((-620, -480, -380, -200), 200, (9, 15)), ((-60, 150, 260, 560), 170, (11, 24)), ((950, 1150, 1250, 1400), 60, (7, 12)), ((1500, 1750, 1880, 1960), 140, (7, 12)))
# Nobody farmed ground steeper than this, as rise over run.
FARMED = 0.18


def closed(geography: dict, year: int) -> BaseGeometry:
    """The streets of a year, which the lots of a town of that age leave free."""
    return shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 0.8) for s in geography["streets"] if place.year(s["from"]) <= year < place.year(s["to"])])


# A year in the middle of each style's age, whose streets its lots leave free.
AGE = {"bronze": -1300, "laconian": -100, "byzantine": 1100, "mystras": 1430, "village": 1780, "new": 1900}


def towns(geography: dict, lanes: BaseGeometry, heights: ground.Ground, seed: int = 431) -> list[Building]:
    """Every town of every age, with the heaps of the fallen houses and the ruins of Mystras. `lanes` are those of Mystras."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    jobs = []
    for quarter, entry in zip(found, entries, strict=True):
        # Towns of different ages share their ground, so each has its whole area.
        same = [e for e in entries[:entries.index(entry)] if e["style"] == entry["style"]]
        area = place.area(entry["area"]).difference(shapely.union_all([place.area(e["area"]) for e in same]))
        quarter.area = area if entry["style"] in ("mystras", "new") else rough(area, 9, 110)
        jobs.append((quarter, entry["style"]))
    sacred = shapely.union_all([place.area(a) for a in geography["sacred"]])
    shut = {style: closed(geography, year).union(lanes) for style, year in AGE.items()}
    shut["laconian"] = shut["laconian"].union(sacred)
    SHARED.update(jobs=jobs, closed=shut, heights=heights, here=place.here())
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i][0].area.area)
    try:
        with ProcessPoolExecutor(min(len(jobs), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_town, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = [house for i in range(len(jobs)) for house in done[i]]
    return [*houses, *level(heaps(houses), heights), *level(walls(houses), heights)]


def _town(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, style = SHARED["jobs"][i]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        order = {"laconian": hamlets, "mystras": hillside}.get(style, by_edge)
        return laid_out([quarter], SHARED["closed"][style], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=5200 if style == "new" else 2600 if style == "laconian" else 1300,
                        lasts=(110, 300), ranks=lambda q, lots, rng: order(q, lots, rng, SHARED["heights"]), gap=1.8 if style == "mystras" else 5.0 if style == "new" else 3.4)


def hamlets(quarter: Quarter, lots: list[shapely.Polygon], rng: np.random.Generator, heights: ground.Ground) -> np.ndarray:
    """A rank for each lot of a village: low around a few chance middles, so that the houses stand in loose groups with fields between."""
    if not lots:
        return np.empty(0)
    middles = np.array([p.centroid.coords[0] for p in lots])
    seeds = middles[rng.choice(len(middles), max(3, round(quarter.area.area / 45_000)))]
    away = np.min(np.hypot(*(middles[:, None, :] - seeds[None, :, :]).transpose(2, 0, 1)), axis=1)
    order = np.argsort(np.argsort(away * rng.uniform(0.45, 1.75, len(lots)) + rng.uniform(0, 45, len(lots)))) / len(lots)
    return np.where(slope(heights, *middles.T) > 0.4, 2.0, order)


def hillside(quarter: Quarter, lots: list[shapely.Polygon], rng: np.random.Generator, heights: ground.Ground) -> np.ndarray:
    """A rank for each lot of Mystras, by chance, and last where the slope is steepest."""
    if not lots:
        return np.empty(0)
    x, y = np.array([p.centroid.coords[0] for p in lots]).T
    steep = slope(heights, x, y)
    return np.where(steep > 1.1, 2.0, np.clip(rng.random(len(lots)) * 0.85 + np.clip((steep - 0.55) / 0.5, 0, 1) * 0.5, 0, 0.995))


def slope(heights: ground.Ground, x: np.ndarray, y: np.ndarray, step: float = 12.0) -> np.ndarray:
    return np.hypot(heights.at(x + step, y) - heights.at(x - step, y), heights.at(x, y + step) - heights.at(x, y - step)) / (2 * step)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    # Houses of a village do not stand in rows.
    turned = lambda own: shapely.affinity.rotate(own, rng.uniform(-28, 28))  # noqa: E731
    if style == "bronze":
        # Rooms of mud brick on footings of field stone under flat roofs of earth.
        great = start > -1460
        return Building(scaled(0.84), "adobe" if throw < 0.25 else "mudbrick", rng.uniform(3, 5.6) if great else rng.uniform(2.6, 3.6), start, end, seed=seed, paved=False)
    if style == "laconian":
        if start < -640:
            # Huts of mud brick and timber under steep roofs of reed.
            return roofed(Building(turned(scaled(0.44)), "hut", rng.uniform(2.2, 2.8), start, end, seed=seed, paved=False), 0.8)
        if start < -230:
            # Plain houses of mud brick under tiles, some around a yard. Their law allowed no tool but the axe
            # for a roof and the saw for a door, says Plutarch (Lykourgos 13).
            kind = "adobe" if throw < 0.35 else "mudbrick"
            return roofed(Building(courtyard(turned(scaled(0.72)), 4) if throw > 0.62 else turned(scaled(0.55)), kind, rng.uniform(2.7, 3.7), start, end, seed=seed, paved=False), 0.42)
        rich = start > -40 and throw < 0.4
        own = Building(courtyard(scaled(0.9), 4.6) if throw < 0.6 else scaled(0.66), "domus" if rich else "house", rng.uniform(3.2, 6.2 if rich else 4.6), start, end, seed=seed, paved=rich)
        return roofed(own, 0.38)
    if style == "byzantine":
        return roofed(Building(scaled(0.84), "byzantine" if throw < 0.4 else "house", rng.uniform(3, 6), start, end, seed=seed), 0.4)
    if style == "mystras":
        # Tall houses with their rooms over a vault, on ground where every terrace counts. Later ones have an upper floor of timber.
        kind = "wooden" if start > 1465 and throw < 0.18 else "house" if throw < 0.35 else "medieval"
        return roofed(Building(scaled(0.9), kind, rng.uniform(5.2, 9.6), start, end, seed=seed, paved=start < 1760), 0.4)
    if style == "village":
        return roofed(Building(scaled(0.5), "medieval" if throw < 0.6 else "house", rng.uniform(3, 6.2), start, end, seed=seed, paved=False), 0.4)
    # The new town: houses of one or two floors along straight streets, with gardens behind.
    kind = "neoclassical" if throw < 0.62 else "plastered"
    return roofed(Building(scaled(0.7), kind, float(rng.choice([4.4, 4.6, 7.8])) * rng.uniform(0.94, 1.06), start, end, seed=seed), 0.4)


def heaps(houses: list[Building]) -> list[Building]:
    """The houses that fire or the earthquake ended, as low heaps until grass covered them or a new house took the lot."""
    key = lambda b: (round(b.shape.centroid.x), round(b.shape.centroid.y))  # noqa: E731
    starts: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        starts.setdefault(key(b), []).append(b.start)
    out = []
    for b in houses:
        at = b.shape.centroid
        fall = next((year for year, after, (x0, y0, x1, y1) in FALLS if b.start < year - 5 and year - 26 <= b.end <= year + after and x0 < at.x < x1 and y0 < at.y < y1), None)
        if fall is None:
            continue
        # What fell in one hour ends in one year, and nobody built there again before it had.
        b.end = min([fall, *(s for s in starts[key(b)] if s > b.start)])
        rng = np.random.default_rng(b.seed)
        end = min([b.end + int(rng.integers(*HEAPS)), *(s for s in starts[key(b)] if s > b.start)])
        if end - b.end >= 4:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.8, 1.7), b.end, end, seed=b.seed, paved=False))
    return out


def level(left: list[Building], heights: ground.Ground) -> list[Building]:
    """What is left of houses, without the heaps on steep ground, where rain and bushes hid them."""
    middles = np.array([b.shape.centroid.coords[0] for b in left]).reshape(-1, 2)
    return [b for b, steep in zip(left, slope(heights, *middles.T), strict=True) if b.kind != "ruin" or steep < 0.24]


def walls(houses: list[Building]) -> list[Building]:
    """The houses of Mystras that Ibrahim's army burned in 1825: of some the walls still stand, and the rest are heaps under bushes."""
    out = []
    for b in houses:
        if not (b.start < BURNED - 5 and BURNED - 30 <= b.end <= BURNED + 62) or b.shape.centroid.x > -5150 or b.shape.centroid.y > 1300 or b.kind == "ruin":
            continue
        b.end, rng = BURNED, np.random.default_rng(b.seed)
        solid = shapely.Polygon(b.shape.exterior)
        if rng.random() < 0.34:
            out.append(Building(courtyard(solid, 0.8), "roofless", b.height * rng.uniform(0.4, 0.85), BURNED, place.NOW, seed=b.seed, paved=False))
        else:
            out.append(Building(solid, "ruin", rng.uniform(0.7, 1.6), BURNED, 1826 + int(rng.integers(30, 160)), seed=b.seed, paved=False))
    return out


def countryside(water: BaseGeometry, geography: dict, heights: ground.Ground) -> list[Building]:
    """The farmhouses of the valley floor and the lower hills."""
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(20)
    return [b for b in farms(water, town, FARMS) if slope(heights, *np.array(b.shape.centroid.coords).T, 20.0)[0] < FARMED]
