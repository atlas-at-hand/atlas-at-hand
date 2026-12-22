"""The houses of Nineveh, Mosul and the villages before today's, of which nobody knows each, so they are estimates
(city/quarters.py).

The quarters are drawn by hand in content/nineveh/geography.yaml, with the share of their lots built on in each year. In the
lower town of Nineveh only a few houses were dug: rooms of mud brick around courts. Old Mosul had houses of rubble and gypsum
mortar around courts with a deep arched room, and doors and columns of carved gypsum.

Where the city was sacked in 612 BCE, by the Mongols, and in the war of 2017, the houses that ended lie as heaps until new ones
or the plain took the ground.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.babylon.fabric import _lot
from atlas.derivations.babylon.river import on_land
from atlas.derivations.cairo.fabric import hamlets, lanes
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Waters
from atlas.derivations.common import SHARED, worker_count

# The city of Sennacherib, its fall, the Mongols, the siege of 1743, and the war of 2017: houses changed with each.
TURNS = (-3000, -1800, -700, -611, 640, 1262, 1743, 2017)
# How many years before and after each of these years a house that ended was a ruin of it, and for how long the ruin lay.
FIRES = {-611: (18, 30, 60, 260), 1262: (6, 10, 30, 140), 2017: (2, 9, 2, 14)}
LOT = 300
# A ruin that would lie longer than this still lies there.
TODAY = 2026
# Feet of walls that the excavators cleared, in metres.
FEET = 1.0
# Groups of huts among the fields: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-5900, -4600, -3600, -2600), 45, (3, 7)), ((-2600, -1900, -1300, -1000), 80, (3, 7)), ((-1000, -800, -620, -590), 210, (3, 9)),
           ((-300, 0, 350, 650), 100, (3, 8)), ((650, 900, 1240, 1270), 140, (3, 8)), ((1500, 1850, 1930, 1985), 130, (3, 8)))


def towns(geography: dict, features: list, waters: Waters, closed: BaseGeometry, seed: int = 705) -> list[Building]:
    """Every quarter of every age, and the heaps and the feet of walls they left."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    for quarter, entry in zip(found, entries, strict=True):
        if not entry.get("exact"):
            quarter.area = rough(quarter.area, 14, 170)
    styles = {e["name"]: e["style"] for e in entries}
    # The lanes of old Mosul are older than its houses.
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "mosuli"]))])
    SHARED.update(found=found, closed=closed, styles=styles, gardens=geography["gardens"], here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = on_land([house for i in range(len(found)) for house in done[i]], waters)
    return [*houses, *heaps(houses), *feet(houses, geography["excavated"])]


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=2900, gap=4)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "mosuli":
        # Rubble and gypsum plaster around a court, with wooden bays over some lanes since Ottoman times.
        kind = "bayed" if start > 1650 and throw < 0.16 else "dusty" if start > 1750 and throw < 0.5 else "mudbrick"
        return Building(courtyard(shape, 4.3) if rng.random() < 0.6 else shape, kind, rng.uniform(4.2, 8.6), start, end, seed=seed)
    if style == "village" or start > 0:
        return Building(courtyard(shape, 3.6) if throw < 0.2 else shape, "mudbrick", rng.uniform(2.8, 4.4), start, end, seed=seed)
    if style == "tell" or start < -1200:
        # Small houses wall to wall, of one storey.
        return Building(courtyard(shape, 3.8) if throw < 0.35 else shape, "mudbrick", rng.uniform(2.6, 4.2), start, end, seed=seed)
    # Assyrian houses: rooms around one or two courts, blank walls to the street, mostly of one storey.
    return Building(courtyard(shape, 4.4) if throw < 0.72 else shape, "mudbrick", rng.uniform(3.4, 5) if throw < 0.65 else rng.uniform(5.5, 7.5), start, end, seed=seed)


def heaps(houses: list[Building]) -> list[Building]:
    """What was left of the houses that a sack or a war destroyed, until a new house took the lot."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        later.setdefault(_lot(b), []).append(b.start)
    out = []
    for b in houses:
        for fire, (before, after, short, long) in FIRES.items():
            if not (fire - before <= b.end <= fire + after and b.start < fire - before):
                continue
            rng = np.random.default_rng(b.seed)
            last = b.end + int(rng.integers(short, long))
            end = min([last if last < TODAY else place.NOW, *(s for s in later[_lot(b)] if s > b.end)])
            if end - b.end >= 4:
                # Grass has not grown over what the last war broke.
                out.append(Building(shapely.Polygon(b.shape.exterior), "mudbrick" if fire > 2000 else "ruin", rng.uniform(0.9, 2.4), b.end, end, seed=b.seed, paved=False))
    return out


def feet(houses: list[Building], excavated: list[dict]) -> list[Building]:
    """The feet of the walls of the last Assyrian houses on the lots that the excavators cleared."""
    areas = [(prep(place.area(e["area"])), place.year(e["from"]), place.year(e["to"])) for e in excavated]
    seen, out = set(), []
    for b in houses:
        key, middle = _lot(b), b.shape.centroid
        if key in seen or not (b.start < -620 < b.end):
            continue
        for area, start, end in areas:
            if area.contains(middle):
                seen.add(key)
                out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 1.2), "mudbrick", FEET, start, end, seed=b.seed, paved=False))
                break
    return out


def villages(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 612) -> list[Building]:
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
    return on_land(laid_out(entries, closed, [], build, turns=(-611, 640, 1262), rng=rng, lot=430, block=1500), waters)


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters, seed: int = 12) -> list[Building]:
    """Small groups of mud houses among the fields."""
    return on_land(hamlets(valley, near, Dry(Waters(shapely.Polygon(), [])), seed, HAMLETS), waters)
