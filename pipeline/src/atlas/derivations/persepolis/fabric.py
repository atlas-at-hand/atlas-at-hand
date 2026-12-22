"""The houses around Persepolis before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The areas are drawn by hand in content/persepolis/geography.yaml, with the share of their lots built on in each year. The houses of Tol-e Bakun
stood wall to wall. Those of the lower town of Parsa ranged from cabins to mansions around a square court, wide apart between gardens. Istakhr was
a walled town of houses around courts, and stubs of its walls stand on its ground since it was left. All were of mud brick or rubble under flat
roofs. The villages of the plain are laid out as Samarkand's: houses along a few lanes, each with a walled garden behind it.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import hamlets, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import ranks
from atlas.derivations.samarkand import fabric as samarkand

LOT = 260
# Groups of farm houses in the plain: from and until when, how many groups, and how many houses in each. The Kor plain had many small villages
# in the 5th millennium BCE, few people from about 900 to 550 BCE, and villages all over it again until the 18th century. The counts are estimates.
HAMLETS = (((-4990, -4600, -3700, -3300), 60, (2, 6)), ((-2100, -1900, -1200, -900), 40, (2, 5)), ((-540, -480, -330, -200), 110, (2, 5)),
           ((-200, 200, 640, 700), 110, (2, 6)), ((700, 900, 1040, 1260), 110, (2, 6)), ((1350, 1550, 1720, 1790), 120, (2, 6)),
           ((1800, 1880, 1950, 1980), 60, (2, 5)))


def towns(geography: dict, dry: Dry, closed: BaseGeometry, heights: ground.Ground, seed: int = 518) -> list[Building]:
    """Every quarter of every age, each laid out by a worker of its own with a seed of its own."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    for quarter, entry in zip(found, entries, strict=True):
        if not entry.get("walled"):
            quarter.area = rough(quarter.area, 18, 130)
    SHARED.update(found=found, closed=closed, styles={e["name"]: e["style"] for e in entries}, heights=heights, here=place.here(), turns=tuple(geography["turns"]))
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    return on_land([house for i in range(len(found)) for house in done[i]], dry)


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], [], build, turns=SHARED["turns"], rng=np.random.default_rng(seed), lot=LOT,
                        block={"bakun": 900, "mansion": 5200, "parsa": 2200}.get(style, 1500),
                        ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap={"bakun": 1.6, "mansion": 14, "parsa": 7}.get(style, 3))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "bakun":
        return Building(shape, "mudbrick", rng.uniform(2.6, 3.6), start, end, seed=seed)
    if style == "mansion":
        # A large house of rooms and porches around a square court, plastered.
        return Building(courtyard(shapely.affinity.scale(shape, 0.8, 0.8), 9), "adobe" if throw < 0.6 else "mudbrick", rng.uniform(5, 7.5), start, end, seed=seed)
    if style == "parsa":
        # Workers and officials, in small houses between their gardens.
        small = shapely.affinity.scale(shape, 0.75, 0.75)
        return Building(courtyard(small, 4) if throw < 0.35 else small, "mudbrick" if rng.random() < 0.8 else "adobe", rng.uniform(2.8, 4.6), start, end, seed=seed)
    if style == "village":
        return Building(courtyard(shape, 4) if throw < 0.4 else shape, "mudbrick", rng.uniform(3, 4.6), start, end, seed=seed)
    # Istakhr: rubble set in mortar and mud brick, many houses with a court and an upper floor.
    return Building(courtyard(shape, 4.4) if throw < 0.65 else shape, "mudbrick" if rng.random() < 0.75 else "rammed", rng.uniform(3.4, 6.8), start, end, seed=seed)


def villages(geography: dict, dry: Dry, closed: BaseGeometry) -> samarkand.Village:
    out = samarkand.villages(geography, dry, closed, seed=226)
    for h in out.houses:
        # Samarkand's were of two floors before the Arabs came. Here they have one at all times.
        h.kind, h.height = "mudbrick", min(h.height, 3.2 + (h.seed % 15) / 10)
    return out


def farms(plain: BaseGeometry, near: BaseGeometry, dry: Dry) -> list[Building]:
    return hamlets(plain, near, dry, 1928, HAMLETS)


ruins = samarkand.ruins
