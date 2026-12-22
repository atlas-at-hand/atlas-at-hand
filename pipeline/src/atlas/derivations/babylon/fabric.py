"""The houses of Babylon, Hillah and the villages before today's, of which nobody knows each, so they are estimates
(city/quarters.py).

The quarters are drawn by hand in content/babylon/geography.yaml, with the share of their lots built on in each year. Only
one of them, Merkes, was dug: blocks of 40 to 80 metres between narrow, almost straight lanes, with houses of 200 to 1,900
square metres around courts. The same kind of houses fills the others. All were of mud brick under flat roofs.

When the Hittites sacked the city and when Sennacherib destroyed it, and again when it emptied under the Greeks and the
Parthians, the houses that ended became low heaps of clay, until new houses or the plain took the ground. Where the
excavators cleared a quarter, the feet of its walls lie open from then on.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.babylon.river import on_land
from atlas.derivations.cairo.fabric import hamlets, lanes
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Waters
from atlas.derivations.common import SHARED, worker_count

# The Hittite sack, Tukulti-Ninurta, Sennacherib, Nebuchadnezzar's rebuilding, Alexander, the Parthians, the founding of
# Hillah and Akif Bey's guns: houses changed with each.
TURNS = (-1594, -1224, -688, -600, -330, -140, 1101, 1916)
# The years after which the ruins of the houses lay about, and for how long.
FIRES = {-1594: (40, 140), -688: (8, 40)}
# In these years the city emptied, and a third of the houses that ended left a heap for some centuries.
EMPTIED, LEFT, LAY = (-320, 500), 0.34, (150, 420)
LOT = 300
# Feet of walls that the excavators cleared, in metres.
FEET = 1.1
# Groups of huts among the fields and palms: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-2200, -1900, -1650, -1500), 90, (3, 8)), ((-1400, -900, -700, -600), 110, (3, 8)), ((-650, -500, -300, 100), 190, (3, 9)),
           ((0, 300, 500, 750), 110, (3, 8)), ((750, 1000, 1200, 1500), 130, (3, 8)), ((1500, 1850, 1930, 1990), 200, (3, 9)))


def towns(geography: dict, features: list, waters: Waters, closed: BaseGeometry, seed: int = 1792) -> list[Building]:
    """Every quarter of every age, and the heaps and the feet of walls they left."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    for quarter, entry in zip(found, entries, strict=True):
        if not entry.get("exact"):
            quarter.area = rough(quarter.area, 14, 170)
    styles = {e["name"]: e["style"] for e in entries}
    # The lanes of old Hillah are older than its houses.
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "hillah"]))])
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
    if style == "hillah":
        # Houses of old bricks from Babylon around a court, with wooden bays over the lane in Ottoman times.
        kind = "bayed" if start > 1600 and throw < 0.5 else "mudbrick"
        return Building(courtyard(shape, 4.2) if throw < 0.5 else shape, kind, rng.uniform(3.8, 8), start, end, seed=seed)
    if style == "village" or start > 0:
        return Building(courtyard(shape, 3.6) if throw < 0.2 else shape, "mudbrick", rng.uniform(2.8, 4.4), start, end, seed=seed)
    # Rooms around a court, blank walls to the street, mostly of one storey.
    return Building(courtyard(shape, 4.4) if throw < 0.72 else shape, "mudbrick", rng.uniform(3.4, 5) if throw < 0.65 else rng.uniform(5.5, 8), start, end, seed=seed)


def heaps(houses: list[Building]) -> list[Building]:
    """What was left of the houses when the city was sacked, destroyed and left, until a new house took the lot."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        later.setdefault(_lot(b), []).append(b.start)
    out = []
    for b in houses:
        rng = np.random.default_rng(b.seed)
        fire = next((fire for fire in FIRES if fire - 45 <= b.end <= fire + 62 and b.start < fire - 45), None)
        if fire is not None:
            start, last = b.end, b.end + int(rng.integers(*FIRES[fire]))
        elif EMPTIED[0] < b.end < EMPTIED[1] and rng.random() < LEFT:
            start, last = b.end, b.end + int(rng.integers(*LAY))
        else:
            continue
        end = min([last, *(s for s in later[_lot(b)] if s > start)])
        if end - start >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.9, 2.2), start, end, seed=b.seed, paved=False))
    return out


def _lot(b: Building) -> tuple[int, int]:
    middle = b.shape.centroid
    return round(middle.x), round(middle.y)


def feet(houses: list[Building], excavated: list[dict]) -> list[Building]:
    """The feet of the walls of Nebuchadnezzar's and the Persians' time on the lots that the excavators cleared."""
    areas = [(prep(place.area(e["area"])), place.year(e["from"]), place.year(e["to"])) for e in excavated]
    seen, out = set(), []
    for b in houses:
        key, middle = _lot(b), b.shape.centroid
        if key in seen or not -620 < b.start < -330:
            continue
        for area, start, end in areas:
            if area.contains(middle):
                seen.add(key)
                out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 1.2), "mudbrick", FEET, start, end, seed=b.seed, paved=False))
                break
    return out


def villages(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 1101) -> list[Building]:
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
    return on_land(laid_out(entries, closed, [], build, turns=(1101,), rng=rng, lot=430, block=1500), waters)


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters, seed: int = 12) -> list[Building]:
    """Small groups of mud houses among the fields and palms."""
    return on_land(hamlets(valley, near, Dry(Waters(shapely.Polygon(), [])), seed, HAMLETS), waters)
