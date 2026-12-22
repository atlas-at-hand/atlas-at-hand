"""The houses of Palmyra before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The quarters are drawn by hand in content/palmyra/geography.yaml, with the share of their lots built on in each year. Most
houses were of mud brick and have left hardly a trace. Along the great street and east of the Temple of Bel some rich ones
of stone, around courts with columns, have been dug.

When the city was sacked in 273 and when it emptied after the Umayyads, the houses that ended became low heaps of clay
and stone, until new houses or the dust took the ground.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.landmarks import cleared
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# Assyria, the first Roman years, the great building works, the sack, Justinian, the walls torn down, the fort of 1132,
# Timur and the move to the new town: houses changed with each.
TURNS = (-732, -30, 130, 273, 527, 745, 1132, 1400, 1700, 1930)
# The years after which the ruins of the houses lay about, and for how long.
FALLS = {273: (60, 260), 745: (60, 220)}
LOT = 260


def towns(geography: dict, closed: BaseGeometry, seed: int = 272) -> dict[str | None, list[Building]]:
    """Every quarter of every age, and the heaps they left, by the court they stand in (`inside`)."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    SHARED.update(found=found, closed=closed, styles={e["name"]: e["style"] for e in entries}, gardens=geography["gardens"], here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    out: dict[str | None, list[Building]] = {}
    for i, entry in enumerate(entries):
        out.setdefault(entry.get("inside"), []).extend(done[i])
    return {court: [*houses, *heaps(houses)] for court, houses in out.items()}


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=2600, gap=4)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "rich" and 60 < start < 300:
        # Houses of limestone and mud brick around courts with columns. "baghdadi" is the buff wall and flat roof that suit them.
        kind = "baghdadi" if throw < 0.6 else "mudbrick"
        return Building(courtyard(shape, 5) if throw < 0.85 else shape, kind, rng.uniform(4.2, 7.5), start, end, seed=seed)
    if style == "village":
        return Building(courtyard(shape, 3.4) if throw < 0.35 else shape, "mudbrick", rng.uniform(2.8, 4.4), start, end, seed=seed)
    # Rooms around a yard, of mud brick on a foot of stones, mostly of one storey.
    return Building(courtyard(shape, 4) if throw < 0.6 else shape, "mudbrick", rng.uniform(3.2, 4.8) if throw < 0.75 else rng.uniform(5.5, 7), start, end, seed=seed)


def heaps(houses: list[Building]) -> list[Building]:
    """What was left of the houses when the city was sacked and when it emptied, until a new house took the lot."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        later.setdefault(_lot(b), []).append(b.start)
    out = []
    for b in houses:
        fall = next((year for year in FALLS if year - 40 <= b.end <= year + 62 and b.start < year - 40), None)
        if fall is None:
            continue
        rng = np.random.default_rng(b.seed)
        end = min([b.end + int(rng.integers(*FALLS[fall])), *(s for s in later[_lot(b)] if s > b.end)])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "adobe", rng.uniform(0.7, 1.9), b.end, end, seed=b.seed, paved=False))
    return out


def _lot(b: Building) -> tuple[int, int]:
    middle = b.shape.centroid
    return round(middle.x), round(middle.y)


def within(houses: list[Building], court: str, entries: list[dict], taken: list[tuple[BaseGeometry, int, int]]) -> list[Building]:
    """The houses that stand inside the court of the landmark `court`, clear of every other landmark. `taken` is the land of
    each phase of each of `entries`, in their order (city/landmarks.py)."""
    owners = [e["id"] for e in entries for _ in e["phases"]]
    return cleared(houses, [land for owner, land in zip(owners, taken, strict=True) if owner != court])
