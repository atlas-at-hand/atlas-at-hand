"""The houses of Susa and the villages before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The quarters are drawn by hand in content/susa/geography.yaml, with the share of their lots built on in each year. The houses of the
first town and of the Elamites stood wall to wall between lanes, of mud brick under flat roofs, the richer ones around paved courts.
Few houses of the time of the Persian kings were found, so theirs stand far apart between gardens. Greeks, Parthians and Arabs built
large houses around courts again.

Where Ashurbanipal, Shapur II and the last wars of the 13th century emptied the city, the houses that ended lie as heaps until new
ones or the grass took the ground.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.fabric import _lot
from atlas.derivations.babylon.river import on_land
from atlas.derivations.cairo.fabric import hamlets
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Waters
from atlas.derivations.common import SHARED, worker_count

# The fire on the high terrace, Sargon, the sack by Ashurbanipal, Darius, the Greek town, Shapur II, the Arabs and the 13th century.
TURNS = (-3700, -2330, -646, -519, -250, 339, 640, 1259)
# How many years before and after each of these years a house that ended was a ruin of it, and for how long the ruin lay.
FIRES = {-646: (6, 14, 40, 160), 339: (4, 12, 30, 130), 1259: (25, 40, 40, 240)}
LOT = 260
# Square metres of a block and the width of the lanes between them, by how the houses look.
BLOCKS = {"first": (900, 1.8), "elamite": (2100, 3.0), "persian": (4200, 8.0), "greek": (2600, 4.5), "islamic": (2300, 3.0), "village": (1500, 3.0)}
# Groups of farm houses in the plain: from and until when, how many groups, and how many houses in each. Surveys found villages here since
# before Susa, most in the time of the Sukkalmah and from the Parthians to the Abbasids, and few in the first centuries of the first
# millennium BCE. The counts are estimates.
HAMLETS = (((-4198, -4150, -3950, -3800), 60, (3, 7)), ((-3750, -3400, -3150, -3050), 60, (3, 7)), ((-2700, -2100, -1700, -1450), 130, (3, 8)),
           ((-1400, -1250, -1130, -1050), 90, (3, 7)), ((-780, -700, -650, -560), 60, (2, 6)), ((-520, -450, -330, -280), 80, (2, 6)),
           ((-250, 50, 300, 420), 170, (3, 8)), ((420, 560, 640, 700), 130, (3, 8)), ((700, 850, 1050, 1260), 170, (3, 8)),
           ((1870, 1925, 1965, 1990), 50, (3, 7)))


def towns(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 4200) -> list[Building]:
    """Every quarter of every age, each laid out by a worker of its own with a seed of its own, and the heaps they left."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    for quarter in found:
        quarter.area = rough(quarter.area, 10, 130)
    SHARED.update(found=found, closed=closed, styles={e["name"]: e["style"] for e in entries}, gardens=geography["gardens"], here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = on_land([house for i in range(len(found)) for house in done[i]], waters)
    return [*houses, *heaps(houses)]


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        block, gap = BLOCKS[style]
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=block, gap=gap)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house that looks like those of its own time, as the lots of a quarter stay where they were for ages."""
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "village":
        return Building(courtyard(shape, 3.6) if throw < 0.3 else shape, "mudbrick", rng.uniform(2.8, 4.2), start, end, seed=seed)
    if start < -2400:
        return Building(courtyard(shape, 3.6) if throw < 0.2 else shape, "mudbrick", rng.uniform(2.6, 3.8), start, end, seed=seed)
    if start < -560:
        # Rooms around one or two courts, blank walls to the lane.
        return Building(courtyard(shape, 4.2) if throw < 0.6 else shape, "mudbrick" if throw < 0.85 else "adobe", rng.uniform(3, 4.6) if throw < 0.8 else rng.uniform(5, 6.6), start, end, seed=seed)
    if start < -280:
        small = shapely.affinity.scale(shape, 0.78, 0.78)
        return Building(courtyard(small, 4) if throw < 0.35 else small, "mudbrick", rng.uniform(2.8, 4.2), start, end, seed=seed)
    if start < 640:
        # Greek, Parthian and Sasanian houses around a court, well built, some of them with an upper floor.
        return Building(courtyard(shape, 4.6) if throw < 0.65 else shape, "adobe" if throw < 0.45 else "mudbrick", rng.uniform(3.2, 4.8) if throw < 0.8 else rng.uniform(5.4, 7), start, end, seed=seed)
    return Building(courtyard(shape, 4.4) if throw < 0.6 else shape, "adobe" if throw < 0.3 else "mudbrick", rng.uniform(3, 4.8) if throw < 0.7 else rng.uniform(5.2, 7.2), start, end, seed=seed)


def heaps(houses: list[Building]) -> list[Building]:
    """What was left of the houses that a sack destroyed, until a new house took the lot."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        later.setdefault(_lot(b), []).append(b.start)
    out = []
    for b in houses:
        for fire, (before, after, short, long) in FIRES.items():
            if not (fire - before <= b.end <= fire + after and b.start < fire - before):
                continue
            rng = np.random.default_rng(b.seed)
            end = min([b.end + int(rng.integers(short, long)), *(s for s in later[_lot(b)] if s > b.end)])
            if end - b.end >= 4:
                out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.7, 1.9), b.end, end, seed=b.seed, paved=False))
    return out


def villages(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 647) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(30).buffer(-30)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], rough(ring, 18, 120), years, np.array([share for _, share in entry["levels"]], float), 190))
    build = lambda _, shape, start, end, rng: house("village", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=430, block=1500), waters)


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters, seed: int = 85) -> list[Building]:
    """Small groups of mud houses among the fields."""
    return on_land(hamlets(valley, near, Dry(Waters(shapely.Polygon(), [])), seed, HAMLETS), waters)
