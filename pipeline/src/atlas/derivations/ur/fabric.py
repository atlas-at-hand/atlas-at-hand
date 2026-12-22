"""The houses of Ur, of the villages around it and of old Nasiriyah before today's, of which nobody knows each, so they are
estimates (city/quarters.py).

The quarters are drawn by hand in content/ur/geography.yaml, with the share of their lots built on in each year. Woolley dug
two of them for the time of Isin and Larsa, AH and EM: houses of about 100 square metres around small courts, on narrow lanes
that bend. The same kind fills the others. In the time of Nebuchadnezzar the houses were several times larger. All were of mud
brick under flat roofs. The first village was of reeds.

When the Elamites sacked the city, when Samsu-iluna emptied it, and when the river left it, the houses that ended became low
heaps of clay. Where the excavators cleared a quarter, the feet of its walls lie open from then on.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.babylon.river import on_land
from atlas.derivations.cairo.fabric import hamlets
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Waters
from atlas.derivations.common import SHARED, worker_count

# The years around which many houses gave way to others: the walled city of Ur-Nammu, the sack by the Elamites, the end under
# Samsu-iluna, and Nebuchadnezzar's plan.
TURNS = (-2100, -2003, -1737, -585)
# A house that ends within these years leaves a heap for so many years, unless a new one takes its lot.
SACKS = (((-2030, -1985), 0.8, (20, 60)), ((-1762, -1690), 0.95, (120, 330)), ((-400, -285), 0.6, (150, 420)))
FEET = 1.1
# Square metres of a lot, by style.
LOTS = {"hut": 130, "early": 170, "city": 165, "suburb": 210, "late": 620, "nasiriyah": 260}
# When farms among the fields began and ended, how many groups there were, and of how many houses. In the empty centuries of
# the plain there were few.
HAMLETS = (((-4400, -3900, -3500, -3000), 40, (2, 6)), ((-3100, -2700, -2300, -2050), 80, (3, 8)), ((-2150, -1950, -1760, -1690), 110, (3, 8)),
           ((-1400, -1250, -1000, -800), 50, (2, 7)), ((-700, -560, -400, -250), 60, (2, 7)), ((-250, 100, 700, 1100), 45, (2, 6)),
           ((1500, 1750, 1900, 1950), 60, (2, 7)), ((1850, 1920, 1965, 1995), 120, (3, 8)))


def towns(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 2112, *, turns: tuple = TURNS, sacks: tuple = SACKS, sizes: dict = LOTS) -> list[Building]:
    """Every quarter of every age, and the heaps and the feet of walls they left. Uruk has its own turns, sacks and sizes of lots."""
    entries = geography["towns"]
    found = [Quarter(q.name, rough(place.area(e["area"]), 6, 90), q.years, q.shares, sizes[e["style"]], q.slack)
             for q, e in zip(quarters(entries), entries, strict=True)]
    SHARED.update(found=found, closed=closed, styles={e["name"]: e["style"] for e in entries}, gardens=geography["gardens"], here=place.here(), turns=turns)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = list(pool.map(_quarter, range(len(found)), [seed + i for i in range(len(found))]))
    finally:
        SHARED.clear()
    houses = on_land([house for part in done for house in part], waters)
    return [*houses, *heaps(houses, sacks), *feet(houses, geography["excavated"])]


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        narrow = style in ("city", "early")
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], build, turns=SHARED["turns"], rng=np.random.default_rng(seed), lot=quarter.lot,
                        block=1500 if narrow else 2600 if style == "late" else 3600 if style == "nasiriyah" else 1300,
                        gap=3 if narrow else 6 if style in ("late", "nasiriyah") else 7)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "hut":
        # Reeds, some with a coat of mud, never filling their lot.
        x, y = shape.centroid.coords[0]
        size = rng.uniform(4, 5.6), rng.uniform(6, 10)
        return Building(shapely.geometry.polygon.orient(place.rectangle(x, y, *size, rng.uniform(0, 180))), "hut" if throw < 0.75 else "mudbrick", rng.uniform(2.6, 3.6), start, end, seed=seed, paved=False)
    if style == "nasiriyah":
        return Building(courtyard(shape, 4.2) if throw < 0.5 else shape, "bayed" if throw > 0.72 else "mudbrick", rng.uniform(3.6, 7.6), start, end, seed=seed)
    if style == "village":
        return Building(courtyard(shape, 3.2) if throw < 0.3 else shape, "mudbrick", rng.uniform(2.7, 4), start, end, seed=seed)
    if style == "late":
        return Building(courtyard(shape, 6.5), "mudbrick", rng.uniform(3.6, 5.4), start, end, seed=seed)
    # Rooms around a small court, blank walls to the lane. Whether they had a second storey is debated, so few have.
    return Building(courtyard(shape, 3.4) if throw < 0.75 else shape, "mudbrick", rng.uniform(3.1, 4.4) if throw < 0.8 else rng.uniform(5.4, 6.8), start, end, seed=seed)


def _lot(b: Building) -> tuple[int, int]:
    middle = b.shape.centroid
    return round(middle.x), round(middle.y)


def heaps(houses: list[Building], sacks: tuple = SACKS) -> list[Building]:
    """What was left of the houses when the city was sacked, emptied and left, until a new house took the lot."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        later.setdefault(_lot(b), []).append(b.start)
    out = []
    for b in houses:
        if b.kind == "hut":
            continue
        rng = np.random.default_rng(b.seed)
        sack = next(((share, lay) for (first, last), share, lay in sacks if first <= b.end <= last), None)
        if sack is None or rng.random() > sack[0]:
            continue
        end = min([b.end + int(rng.integers(*sack[1])), *(s for s in later[_lot(b)] if s >= b.end)])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.9, 2.2), b.end, end, seed=b.seed, paved=False))
    return out


def feet(houses: list[Building], excavated: list[dict]) -> list[Building]:
    """The feet of walls on the lots that the excavators cleared, of the houses of the years that they dug."""
    out, seen = [], set()
    for entry in excavated:
        area, (first, last) = prep(place.area(entry["area"])), entry["of"]
        for b in houses:
            key = _lot(b)
            if key not in seen and first <= b.start < last and area.contains(b.shape.centroid):
                seen.add(key)
                out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 1.1), "mudbrick", FEET, place.year(entry["from"]), place.year(entry["to"]), seed=b.seed, paved=False))
    return out


def villages(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 1922) -> list[Building]:
    rng = np.random.default_rng(seed)
    out = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(20).buffer(-20)
        style, years = entry["style"], np.array([place.year(year) for year, _ in entry["levels"]])
        quarter = Quarter(entry["name"], rough(ring, 10, 120), years, np.array([share for _, share in entry["levels"]], float), 130 if style == "hut" else 190, 2 if style == "hut" else 8)
        build = lambda _, shape, start, end, rng, style=style: house(style, shape, start, end, rng)  # noqa: E731
        out += laid_out([quarter], closed, [], build, turns=(), rng=rng, lot=430, block=1300, gap=6)
    return on_land(out, waters)


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters, seed: int = 12, ages: tuple = HAMLETS) -> list[Building]:
    """Small groups of mud houses among the fields."""
    return on_land(hamlets(valley, near, Dry(Waters(shapely.Polygon(), [])), seed, ages), waters)
