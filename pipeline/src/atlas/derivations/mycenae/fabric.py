"""The houses of the plain of Argos before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The areas are drawn by hand in content/mycenae/geography.yaml, with the share of their lots built on in each year. The Bronze
Age towns and the later ones lay along other streets, so their lots are laid out apart, before and after SPLIT. Houses that
ended in one of the FIRES became heaps until a new house took the lot or the grass covered them, and the footings of the
Mycenaean houses that the excavators cleared lie open since.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard, outlines
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import FOOTING, ranks
from atlas.derivations.troy.fabric import SPLIT, split

# The years, counted as astronomers do, in which places fell, each with the box it holds for (west, south, east, north in
# metres from the middle): the houses outside the walls of Mycenae, all the palaces, Mycenae and Tiryns to Argos, Argos to
# the Goths, and Argos in the war of independence.
PLAIN, NORTH, TIRYNS, ARGOS = (-13_000, -13_000, 13_000, 13_000), (-1500, 7500, 500, 9800), (3000, -6200, 4000, -5100), (-4200, -3200, -2000, -600)
FIRES = ((-1229, NORTH), (-1189, PLAIN), (-467, NORTH), (-467, TIRYNS), (396, ARGOS), (1822, ARGOS))
# Houses were built anew after each, and when a town changed hands or was planned anew.
TURNS = (-2199, -1999, -1699, -1399, -1229, -1189, -1049, -699, -467, -299, 30, 396, 620, 1212, 1473, 1540, 1686, 1715, 1822, 1829, 1922)
# How long the heaps of a burned house stood out where nothing was built on them.
HEAPS = (12, 70)
LOT = 230


def closed(geography: dict, early: bool) -> BaseGeometry:
    """The streets that the lots of the Bronze Age, or those of the later towns, leave free."""
    used = [s for s in geography["streets"] if (place.year(s["from"]) < SPLIT if early else place.year(s["to"]) > SPLIT)]
    return shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 0.6) for s in used])


def towns(geography: dict, heights: ground.Ground, seed: int = 1876) -> list[Building]:
    """Every town of every age, the heaps of the burned ones and the footings that the excavators cleared."""
    jobs = []
    for early, entries in zip((True, False), split(geography["towns"]), strict=True):
        found = quarters(entries, lot=LOT)
        for quarter, entry in zip(found, entries, strict=True):
            if not entry.get("exact"):
                quarter.area = rough(quarter.area, 9, 90)
        jobs += [(q, e["style"], early) for q, e in zip(found, entries, strict=True) if q.shares.max() > 0 and not q.area.is_empty]
    SHARED.update(jobs=jobs, closed={early: closed(geography, early) for early in (True, False)}, heights=heights, here=place.here())
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i][0].area.area)
    try:
        with ProcessPoolExecutor(min(len(jobs), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_town, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = [house for i in range(len(jobs)) for house in done[i]]
    return [*houses, *heaps(houses), *footings(houses, geography["excavated"])]


def _town(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, style, early = SHARED["jobs"][i]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        narrow = style in ("venetian", "old", "bronze")
        return laid_out([quarter], SHARED["closed"][early], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=1100,
                        lasts=(120, 300), ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=1.8 if narrow else 3.0)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    tiled = lambda own, pitch=0.38: roofed(own, pitch)  # noqa: E731
    if start < -2990:
        return Building(scaled(0.6), "mudbrick", rng.uniform(2.4, 3.2), start, end, seed=seed, paved=False)
    if start < SPLIT:
        # Rooms of mud brick on footings of field stone under flat roofs of earth, in the time of the palaces often with an upper floor.
        great = -1420 < start < -1200
        kind = "adobe" if throw < (0.3 if great else 0.1) else "mudbrick"
        return Building(scaled(0.88 if great else 0.8), kind, rng.uniform(3.2, 6.4) if great else rng.uniform(2.6, 3.9), start, end, seed=seed, paved=great)
    if start < -480:
        own = Building(scaled(0.72), "adobe" if throw < 0.35 else "mudbrick", rng.uniform(2.8, 4.2), start, end, seed=seed, paved=False)
        return tiled(own) if throw > 0.6 and start > -640 else own
    if start < 500:
        # Greek and Roman houses around a small court, plastered, under tiles.
        kind = "domus" if throw < 0.3 else "house"
        return tiled(Building(courtyard(shape, 4.5) if throw < 0.6 else scaled(0.9), kind, rng.uniform(3.4, 6.4), start, end, seed=seed))
    if style == "venetian" and start < 1535:
        return tiled(Building(scaled(0.97), "medieval", rng.uniform(5.5, 10), start, end, seed=seed), 0.42)
    if style == "venetian" and start < 1822:
        # Stone below and an upper floor of timber that stands out, as Ottoman towns built.
        return tiled(Building(scaled(0.96), "wooden" if throw < 0.5 else "medieval", rng.uniform(5.5, 9.5), start, end, seed=seed), 0.42)
    if start < 1822:
        own = Building(scaled(0.85 if style == "old" else 0.55), "medieval" if throw < 0.5 else "house", rng.uniform(3, 6), start, end, seed=seed, paved=style == "old")
        return tiled(own, 0.4)
    kind = "neoclassical" if style in ("venetian", "pronoia") or throw < 0.6 else "plastered"
    tall = rng.choice([7.6, 8.2, 11.4]) if style == "venetian" else rng.choice([4.2, 4.4, 7.8])
    return tiled(Building(scaled(0.96 if style == "venetian" else 0.66), kind, float(tall) * rng.uniform(0.94, 1.06), start, end, seed=seed), 0.4)


def burned(b: Building) -> bool:
    at = b.shape.centroid
    return any(fire - 30 <= b.end <= fire + 62 and b.start < fire - 30 and x0 < at.x < x1 and y0 < at.y < y1 for fire, (x0, y0, x1, y1) in FIRES)


def heaps(houses: list[Building]) -> list[Building]:
    """The houses that a fire ended, as low heaps until grass covered them or a new house took the lot."""
    key = lambda b: (round(b.shape.centroid.x), round(b.shape.centroid.y))  # noqa: E731
    starts: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        starts.setdefault(key(b), []).append(b.start)
    out = []
    for b in houses:
        if not burned(b):
            continue
        rng = np.random.default_rng(b.seed)
        end = min([b.end + int(rng.integers(*HEAPS)), *(s for s in starts[key(b)] if s > b.end)])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.9, 1.9), b.end, end, seed=b.seed, paved=False))
    return out


def footings(houses: list[Building], excavated: list[dict]) -> list[Building]:
    """The footings of the Mycenaean houses on the ground that the excavators cleared, from the year they did."""
    areas = [(prep(place.area(e["area"])), place.year(e["from"])) for e in excavated]
    seen, out = set(), []
    for b in houses:
        at = b.shape.centroid
        key = (round(at.x), round(at.y))
        if not -1420 < b.start < -1190 or key in seen:
            continue
        year = next((year for area, year in areas if area.contains(at)), None)
        if year is not None:
            seen.add(key)
            out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 1.1), "inca", FOOTING, year, place.NOW, seed=b.seed, paved=False))
    return out


def villages(standing: list[Building], geography: dict, seed: int = 1700) -> list[Building]:
    """An earlier house before many of today's village houses, from a year drawn for each square kilometre."""
    rng = np.random.default_rng(seed)
    # The towns have houses of their own, and Nea Kios and New Tiryns are younger.
    towns_ = prep(outlines(geography["later"])[-1][1])
    first, last = (place.year(y) for y in geography["village_years"])
    cells: dict[tuple[int, int], int] = {}
    out = []
    for b in standing:
        at = b.shape.centroid
        if b.start < 1900 or not 45 < b.shape.area < 400 or towns_.contains(at) or b.kind in ("church", "farm", "hall") or rng.random() > 0.5:
            continue
        cell = (int(at.x // 1000), int(at.y // 1000))
        if cell not in cells:
            cells[cell] = int(rng.integers(first, last))
        start = cells[cell] + int(rng.integers(0, 60))
        if b.start - start >= 20:
            own = Building(shapely.affinity.scale(shapely.Polygon(b.shape.exterior), 0.8, 0.8), "house" if rng.random() < 0.6 else "mudbrick", rng.uniform(3, 5.4), start, b.start,
                           seed=int(rng.integers(1, 32000)), paved=False)
            out.append(roofed(own, 0.4))
    return out
