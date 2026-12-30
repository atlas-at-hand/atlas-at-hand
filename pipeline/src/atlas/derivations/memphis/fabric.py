"""The houses of Memphis, of the towns below the pyramids and of the villages before today's, of which nobody knows each, so they are
estimates (city/quarters.py).

The quarters are drawn by hand in content/memphis/geography.yaml, with the share of their lots built on in each year. All
houses were of mud brick under flat roofs. The monks of Jeremiah lived in cells of one or two floors side by side. In Helwan,
the spa of the 1870s, villas and hotels stood along straight streets in the desert.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.cairo.fabric import hamlets
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.shores import Waters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.memphis.river import on_land

# The towns of the pyramids, the Middle and the New Kingdom, the end of the New Kingdom, the Assyrians, Alexander, the Romans, the
# legion, the Arabs and the spa: houses changed with each.
TURNS = (-2585, -2280, -1950, -1545, -1070, -665, -332, -30, 297, 641, 1870)
LOT = 230
# Houses that ended in these years left a heap, for this many years: the city when its people moved to Fustat, and the suburbs before it.
HEAPS = {"Memphis": ((450, 1100), 0.55, (300, 900)), "Kom el-Fakhry": ((450, 1000), 0.55, (300, 900)),
         "The northern suburb of Memphis": ((200, 800), 0.25, (120, 420)), "The southern suburb of Memphis": ((200, 800), 0.25, (120, 420)),
         "Houses of the monks of Jeremiah": ((800, 960), 0.7, (200, 500))}
# By then the people of the villages had dug up most heaps for their fields.
CLEARED = 1870
# Feet of walls that the excavators cleared, in metres.
FEET = 1.0
# Groups of huts among the fields: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-3130, -2900, -2200, -1900), 150, (3, 8)), ((-2000, -1700, -1100, -700), 190, (3, 9)), ((-750, -400, 100, 400), 190, (3, 9)),
           ((100, 400, 700, 1000), 150, (3, 8)), ((900, 1300, 1500, 1800), 170, (3, 8)), ((1600, 1880, 1940, 1990), 260, (3, 9)))
# The share of plastered houses in the villages and towns since 1880.
PLASTERED = 0.4


def towns(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 1851, turns: tuple[int, ...] = TURNS, left: dict = HEAPS) -> list[Building]:
    """Every quarter of every age, with the heaps and the feet of walls that some of them left. Abydos has `turns` and heaps (`left`) of its own."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    for quarter, entry in zip(found, entries, strict=True):
        if not entry.get("exact"):
            quarter.area = rough(quarter.area, 16, 190)
    SHARED.update(found=found, turns=turns, closed=closed, entries=entries, gardens=geography["gardens"], here=place.here())
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = list(pool.map(_quarter, range(len(found)), [seed + i for i in range(len(found))]))
    finally:
        SHARED.clear()
    out = []
    for entry, houses in zip(entries, done, strict=True):
        dry = on_land(houses, waters)
        out += [*dry, *heaps(entry["name"], dry, left), *feet(entry["name"], dry, geography["excavated"])]
    return out


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, entry = SHARED["found"][i], SHARED["entries"][i]
        lot = entry.get("lot", LOT)
        build = lambda _, shape, start, end, rng: house(entry["style"], shape, start, end, rng)  # noqa: E731
        block = 1100 if lot < 150 else 5200 if lot > 400 else 2600
        return laid_out([quarter], SHARED["closed"], SHARED["gardens"], build, turns=SHARED["turns"], rng=np.random.default_rng(seed), lot=lot, block=block, gap=2 if lot < 150 else 4)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "jeme":
        return Building(shape, "mudbrick", rng.uniform(3, 4.2) if throw < 0.6 else rng.uniform(5.5, 7.5), start, end, seed=seed)
    if style == "helwan":
        # Villas in gardens and some houses of several floors.
        kind = "khedival" if throw < 0.6 else "painted"
        return Building(shape, kind, rng.uniform(5, 9) if throw < 0.8 else rng.uniform(9, 14), start, end, seed=seed)
    if style == "village" and start < 640:
        style = "ancient"
    if start > 1880 and rng.random() < PLASTERED:
        return Building(shape, "painted", rng.uniform(3.4, 9), start, end, seed=seed)
    if style == "ancient":
        # Houses of ancient Egypt had one or two floors, and those of the rich stood around a court.
        return Building(courtyard(shape, 4.2) if throw < 0.42 else shape, "mudbrick", rng.uniform(3.2, 4.8) if throw < 0.6 else rng.uniform(5.4, 8.2), start, end, seed=seed)
    return Building(courtyard(shape, 3.8) if throw < 0.3 else shape, "mudbrick", rng.uniform(3, 6), start, end, seed=seed)


def heaps(name: str, houses: list[Building], left: dict = HEAPS) -> list[Building]:
    """What was left of the houses of a quarter that emptied."""
    if name not in left:
        return []
    (first, last), share, lay = left[name]
    out = []
    for b in houses:
        rng = np.random.default_rng(b.seed)
        if first <= b.end <= last and rng.random() < share:
            end = b.end + int(rng.integers(*lay))
            end = min(end, CLEARED + b.seed % 9) if first > 0 else end
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(1.1, 3.2), b.end, end, seed=b.seed, paved=False))
    return out


def feet(name: str, houses: list[Building], excavated: list[dict]) -> list[Building]:
    """The feet of the walls on the lots that the excavators cleared, each lot once."""
    seen, out = set(), []
    for entry in excavated:
        if entry["name"] != name:
            continue
        area = prep(place.area(entry["area"]))
        for b in houses:
            middle = b.shape.centroid
            key = round(middle.x), round(middle.y)
            if key not in seen and area.contains(middle):
                seen.add(key)
                out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 0.9), "mudbrick", FEET, place.year(entry["from"]), place.year(entry["to"]), seed=b.seed, paved=False))
    return out


def villages(geography: dict, waters: Waters, closed: BaseGeometry, seed: int = 1799) -> list[Building]:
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
    return on_land(laid_out(entries, closed, [], build, turns=(-1950, -665, 1250), rng=rng, lot=430, block=1500), waters)


def farms(valley: BaseGeometry, near: BaseGeometry, waters: Waters, seed: int = 12, groups: tuple = HAMLETS) -> list[Building]:
    """Small groups of mud houses among the fields."""
    return on_land(hamlets(valley, near, Dry(Waters(shapely.Polygon(), [])), seed, groups), waters)
