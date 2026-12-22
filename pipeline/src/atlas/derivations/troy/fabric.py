"""The houses of Troy, of its lower city, of the Greek towns on the coast and of the lost villages, of which nobody knows each,
so they are estimates (city/quarters.py).

The areas are drawn by hand in content/troy/geography.yaml, with the share of their lots built on in each year. The Bronze Age
town and the Greek and Roman city lay along other streets, so their lots are laid out apart, before and after SPLIT. The
houses that stood in one of the FIRES became heaps of burned brick until a new house took the lot or the grass covered them,
and the footings of the houses that the excavators cleared lie open since.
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

# The years, counted as astronomers do, in which Troy I, Troy II, Troy VI, Troy VIIa and Troy VIIb fell to fires or an
# earthquake, Fimbria took Ilion, and two earthquakes struck.
FIRES = (-2549, -2299, -1299, -1179, -949, -84, 505)
# Houses were built anew after each, and when the city changed: Troy VI, the Greeks, the Hellenistic city, Augustus, the Goths.
TURNS = tuple(sorted((*FIRES, -1999, -1749, -699, -229, -19, 262, 1914)))
# How long the heaps of a burned house stood out where nothing was built on them.
HEAPS = (12, 70)
# From this year on the lots follow the streets of the Greek city.
SPLIT = -800
LOT = 230


def split(entries: list[dict], year: int = SPLIT) -> tuple[list[dict], list[dict]]:
    """The towns with their levels before a year, and with those after it."""
    early, late = [], []
    for entry in entries:
        years, shares = [place.year(y) for y, _ in entry["levels"]], [s for _, s in entry["levels"]]
        at = float(np.interp(year, years, shares, left=0, right=0))
        before = [[y, s] for y, s in zip(years, shares, strict=True) if y < year]
        after = [[y, s] for y, s in zip(years, shares, strict=True) if y > year]
        # A town with nothing on it in one half still holds its ground there.
        early.append({**entry, "levels": [*before, [year, at]] if before else [[year - 1, 0], [year, 0]]})
        late.append({**entry, "levels": [[year, at], *after] if after else [[year, 0], [year + 1, 0]]})
    return early, late


def closed(geography: dict, early: bool) -> BaseGeometry:
    """The streets and ditches that the lots of the Bronze Age, or those of the later city, leave free."""
    used = [(e, e["width"] / 2 + (1 if e in geography["streets"] else 3)) for e in (*geography["streets"], *geography["ditches"])]
    return shapely.union_all([place.line(e["points"]).buffer(by) for e, by in used if (place.year(e["from"]) < SPLIT) == early])


def towns(geography: dict, heights: ground.Ground, seed: int = 1870) -> list[Building]:
    """Every town of every age, the heaps of the burned ones and the footings that the excavators cleared."""
    jobs = []
    for early, entries in zip((True, False), split(geography["towns"]), strict=True):
        found = quarters(entries, lot=LOT)
        for quarter, entry in zip(found, entries, strict=True):
            if not entry.get("exact"):
                quarter.area = rough(quarter.area, 9, 90)
        jobs += [(q, e["style"], early) for q, e in zip(found, entries, strict=True) if q.shares.max() > 0]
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
        return laid_out([quarter], SHARED["closed"][early], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=1100,
                        lasts=(120, 300), ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=2.0)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    if style == "village":
        # The Ottoman villages: rubble and mud brick, the better houses under tiles.
        own = Building(scaled(0.7), "whitewashed" if throw < 0.45 else "mudbrick", rng.uniform(3.2, 6.2), start, end, seed=seed, paved=False)
        return roofed(own, 0.4) if throw < 0.7 else own
    if style == "hut" or start < -2990:
        return Building(scaled(0.6), "mudbrick", rng.uniform(2.4, 3.2), start, end, seed=seed, paved=False)
    if start < -1760:
        # Rooms of mud brick on footings of field stone, wall to wall, under flat roofs of earth.
        return Building(scaled(0.93), "mudbrick", rng.uniform(2.8, 4.2), start, end, seed=seed)
    if start < -1310:
        # Troy VI: larger houses that stood apart, some of two floors.
        return Building(scaled(0.85), "adobe" if throw < 0.15 else "mudbrick", rng.uniform(3.2, 6.2), start, end, seed=seed)
    if start < SPLIT:
        # Troy VII: small houses of one floor that share their walls.
        return Building(scaled(0.96), "mudbrick", rng.uniform(2.8, 3.8), start, end, seed=seed)
    if start < -330:
        return Building(scaled(0.85), "adobe" if throw < 0.35 else "mudbrick", rng.uniform(3, 4.6), start, end, seed=seed)
    if start < 500:
        # Greek and Roman houses around a small court, plastered, under tiles.
        kind = "domus" if throw < 0.3 else "house"
        return roofed(Building(courtyard(shape, 4.5) if throw < 0.6 else scaled(0.92), kind, rng.uniform(3.6, 6.8), start, end, seed=seed), 0.38)
    own = Building(scaled(0.75), "house" if throw < 0.5 else "mudbrick", rng.uniform(2.8, 4), start, end, seed=seed, paved=False)
    return roofed(own, 0.4) if own.kind == "house" else own


def heaps(houses: list[Building]) -> list[Building]:
    """The houses that a fire or an earthquake ended, as low heaps until grass covered them or a new house took the lot."""
    starts: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        at = b.shape.centroid
        starts.setdefault((round(at.x), round(at.y)), []).append(b.start)
    out = []
    for b in houses:
        if not any(fire - 30 <= b.end <= fire + 62 and b.start < fire - 30 for fire in FIRES):
            continue
        rng, at = np.random.default_rng(b.seed), b.shape.centroid
        end = min([b.end + int(rng.integers(*HEAPS)), *(s for s in starts[(round(at.x), round(at.y))] if s > b.end)])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.9, 1.9), b.end, end, seed=b.seed, paved=False))
    return out


def footings(houses: list[Building], excavated: list[dict]) -> list[Building]:
    """The footings of the late Bronze Age houses on the lots that the excavators cleared, from the year they did."""
    areas = [(prep(place.area(e["area"])), place.year(e["from"])) for e in excavated]
    seen, out = set(), []
    for b in houses:
        at = b.shape.centroid
        key = (round(at.x), round(at.y))
        if not -1760 < b.start < FIRES[3] or key in seen:
            continue
        year = next((year for area, year in areas if area.contains(at)), None)
        if year is not None:
            seen.add(key)
            out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 1.1), "inca", FOOTING, year, place.NOW, seed=b.seed, paved=False))
    return out


def villages(standing: list[Building], site: BaseGeometry, geography: dict, seed: int = 1834) -> list[Building]:
    """An earlier house before many of today's village houses, from a year drawn for each square kilometre."""
    rng = np.random.default_rng(seed)
    core = prep(place.area(geography["village"]["area"]))
    # Kumkale and Tevfikiye are younger villages, and their years are in `later`.
    young = prep(outlines(geography["later"])[-1][1])
    first, last = (place.year(y) for y in geography["village"]["years"])
    cells: dict[tuple[int, int], int] = {}
    out = []
    shapely.prepare(site)
    for b in standing:
        at = b.shape.centroid
        if b.start < 1930 or b.shape.area > 400 or site.contains(at) or young.contains(at) or b.kind in ("mosque", "farm", "hall") or rng.random() > 0.65:
            continue
        cell = (int(at.x // 1000), int(at.y // 1000))
        if cell not in cells:
            cells[cell] = int(rng.integers(first, last))
        start = int(rng.integers(first - 40, first + 60)) if core.contains(at) else cells[cell] + int(rng.integers(0, 60))
        if b.start - start >= 20:
            own = Building(shapely.affinity.scale(shapely.Polygon(b.shape.exterior), 0.85, 0.85), "mudbrick", rng.uniform(3, 4.2), start, b.start, seed=int(rng.integers(1, 32000)), paved=False)
            out.append(own)
    return out
