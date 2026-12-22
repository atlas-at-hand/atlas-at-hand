"""The houses of Delphi and its valley before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The areas are drawn by hand in content/delphi/geography.yaml, with the share of their lots built on in each year. The Bronze Age
villages and the later towns lay along other streets, so their lots are laid out apart, before and after SPLIT.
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
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import ranks
from atlas.derivations.mycenae.fabric import closed, footings, villages
from atlas.derivations.troy.fabric import SPLIT, split

# Houses were built anew after each of these years, counted as astronomers do: fires, wars, earthquakes, or a new age.
TURNS = (-1999, -1599, -1299, -1189, -799, -589, -372, -338, -190, 30, 330, 450, 551, 620, 1210, 1410, 1580, 1676, 1825, 1870)
LOT = 210


def towns(geography: dict, heights: ground.Ground, seed: int = 1892) -> list[Building]:
    """Every town of every age, and the footings that the excavators cleared."""
    jobs = []
    for early, entries in zip((True, False), split(geography["towns"]), strict=True):
        found = quarters(entries, lot=LOT)
        for quarter, entry, area in zip(found, entries, own_ground(entries), strict=True):
            quarter.area = area
            if not entry.get("exact"):
                quarter.area = rough(quarter.area, 6, 70)
        jobs += [(q, e["style"], early) for q, e in zip(found, entries, strict=True) if q.shares.max() > 0 and not q.area.is_empty]
    SHARED.update(jobs=jobs, closed={early: closed(geography, early) for early in (True, False)}, heights=heights, here=place.here())
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i][0].area.area)
    try:
        with ProcessPoolExecutor(min(len(jobs), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_town, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = [house for i in range(len(jobs)) for house in done[i]]
    return [*houses, *footings(houses, geography["excavated"])]


def own_ground(entries: list[dict]) -> list[BaseGeometry]:
    """The land of each quarter without that of the quarters before it in the file that were lived in at the same time.

    Kastri stood on the ruins of the ancient town, so the two share their ground.
    """
    areas = [place.area(e["area"]) for e in entries]
    lived = []
    for e in entries:
        years = [place.year(y) for i, (y, _) in enumerate(e["levels"]) if any(share > 0 for _, share in e["levels"][max(i - 1, 0) : i + 2])]
        lived.append((min(years), max(years)) if years else (0, 0))
    return [area.difference(shapely.union_all([areas[j] for j in range(i) if lived[j][0] < lived[i][1] and lived[i][0] < lived[j][1]]))
            for i, area in enumerate(areas)]


def _town(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, style, early = SHARED["jobs"][i]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        steep = style in ("delphi", "village")
        return laid_out([quarter], SHARED["closed"][early], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=1000,
                        lasts=(120, 300), ranks=lambda q, lots, rng: _filling(q, lots, rng, steep), gap=2.2)


def _filling(quarter, lots: list, rng: np.random.Generator, steep: bool) -> np.ndarray:
    """The order in which lots fill. Delphi, Arachova and Kastri climb slopes on which the other towns would not build."""
    return rng.random(len(lots)) if steep else ranks(quarter, lots, rng, SHARED["heights"])


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    if start < SPLIT:
        # Rooms of mud brick on footings of field stone under flat roofs of earth.
        kind = "adobe" if throw < 0.2 else "mudbrick"
        return Building(scaled(0.82), kind, rng.uniform(2.6, 4.6 if start > -1420 else 3.4), start, end, seed=seed, paved=False)
    if start < -480:
        own = Building(scaled(0.76), "adobe" if throw < 0.35 else "mudbrick", rng.uniform(2.8, 4.4), start, end, seed=seed, paved=False)
        return roofed(own, 0.36) if throw > 0.5 and start > -640 else own
    if start < 700:
        # Greek and Roman houses, plastered, under tiles, some around a small court.
        kind = "domus" if throw < 0.3 else "house"
        shape = courtyard(shape, 4) if throw < 0.4 and shape.area > 150 else scaled(0.9)
        return roofed(Building(shape, kind, rng.uniform(3.4, 6.2), start, end, seed=seed), 0.36)
    if start < 1826:
        own = Building(scaled(0.85 if style == "old" else 0.62), "medieval" if throw < 0.6 else "house", rng.uniform(3, 6), start, end, seed=seed, paved=style == "old")
        return roofed(own, 0.4)
    if style == "galaxidi":
        # The houses of captains and merchants, of two or three floors.
        return roofed(Building(scaled(0.74), "neoclassical", float(rng.choice([7.4, 7.8, 10.6])) * rng.uniform(0.94, 1.06), start, end, seed=seed), 0.4)
    kind = "neoclassical" if style == "town" and throw < 0.5 else "medieval" if throw < 0.6 else "plastered"
    return roofed(Building(scaled(0.66), kind, float(rng.choice([4.2, 6.6, 7])) * rng.uniform(0.94, 1.06), start, end, seed=seed, paved=style != "village"), 0.4)


__all__ = ["house", "towns", "villages"]
