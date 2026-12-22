"""The houses of Ephesus before today's, of the towns before it on the plain and on Ayasuluk, and of the towns around, of which
nobody knows each, so they are estimates (city/quarters.py).

The areas are drawn by hand in content/ephesus/geography.yaml, with the share of their lots built on in each year. The town by
the temple and the city of Lysimachus lay along other streets, so their lots are laid out apart, before and after SPLIT. The
houses that stood when an earthquake, a raid or a war struck became heaps until a new house took the lot. After the last of
those the city was mostly left, so its heaps lie for centuries.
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
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import ranks
from atlas.derivations.troy.fabric import split

# The years, counted as astronomers do, in which houses fell in numbers, and how long their heaps stood out: the earthquakes
# and the Gothic raid of about 262, and the destruction of about 614.
FALLS = {262: (12, 70), 614: (120, 900)}
# Houses were built anew after each, and when the city changed: the Greeks came, the great temple was built, Lysimachus moved the
# city, Rome took it, the earthquake of 23, the beylik, and the wars of the 20th century.
TURNS = tuple(sorted((*FALLS, -999, -549, -128, 23, 1090, 1304, 1402, 1922)))
# From this year on the lots follow the streets of the city of Lysimachus.
SPLIT = -291
LOT = 260


def closed(geography: dict, early: bool) -> BaseGeometry:
    """The streets, which no lot takes: those of the older towns, or those of the city since Lysimachus."""
    return shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"] if (place.year(s["from"]) < SPLIT) == early])


def towns(geography: dict, heights: ground.Ground, seed: int = 431) -> list[Building]:
    """Every town of every age, and the heaps of the fallen ones."""
    jobs = []
    for early, entries in zip((True, False), split(geography["towns"], SPLIT), strict=True):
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
    return [*houses, *heaps(houses)]


def _town(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, style, early = SHARED["jobs"][i]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"][early], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=1500,
                        lasts=(120, 320), ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=2.5)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    if style == "village" or (style == "hill" and start > 1290):
        # The Turkish and Ottoman towns: rubble and mud brick, plastered, most of them under tiles.
        own = Building(scaled(0.76), "whitewashed" if throw < 0.6 else "mudbrick", rng.uniform(3.2, 6.6), start, end, seed=seed, paved=False)
        return roofed(own, 0.4) if throw < 0.8 else own
    if start < -2990:
        return Building(scaled(0.72), "mudbrick", rng.uniform(2.4, 3.3), start, end, seed=seed, paved=False)
    if start < SPLIT:
        # Rooms of mud brick on footings of field stone under flat roofs of earth, and some under tiles from the 6th century BCE on.
        own = Building(scaled(0.86), "adobe" if throw < 0.3 else "mudbrick", rng.uniform(2.8, 4.8), start, end, seed=seed)
        return roofed(own, 0.35) if start > -580 and throw < 0.45 else own
    if style == "city" and start < 600:
        # Greek and Roman houses around a small court, plastered, under tiles, some of two or three floors on the terraces.
        kind = "domus" if throw < 0.35 else "house"
        height = rng.uniform(4, 7.4) if start < 0 or throw < 0.7 else rng.uniform(6.5, 10.5)
        return roofed(Building(courtyard(shape, 5) if throw < 0.6 else scaled(0.94), kind, height, start, end, seed=seed), 0.38)
    if start < 600:
        return roofed(Building(scaled(0.9), "house", rng.uniform(3.4, 6), start, end, seed=seed), 0.38)
    # Byzantine houses of rubble and old bricks.
    own = Building(scaled(0.8), "house" if throw < 0.55 else "mudbrick", rng.uniform(2.9, 5), start, end, seed=seed, paved=style != "hill")
    return roofed(own, 0.4) if own.kind == "house" else own


def heaps(houses: list[Building]) -> list[Building]:
    """The houses that fell in one of the FALLS, as low heaps until earth and grass covered them or a new house took the lot."""
    starts: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        at = b.shape.centroid
        starts.setdefault((round(at.x), round(at.y)), []).append(b.start)
    out = []
    for b in houses:
        fall = next((year for year in FALLS if year - 30 <= b.end <= year + 62 and b.start < year - 30), None)
        if fall is None:
            continue
        rng, at = np.random.default_rng(b.seed), b.shape.centroid
        end = min([b.end + int(rng.integers(*FALLS[fall])), *(s for s in starts[(round(at.x), round(at.y))] if s > b.end)])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.9, 2.2), b.end, end, seed=b.seed, paved=False))
    return out


def villages(standing: list[Building], site: BaseGeometry, geography: dict, seed: int = 1702) -> list[Building]:
    """An earlier house before many of today's outside the towns that the geography fills, from a year drawn for each square kilometre."""
    rng = np.random.default_rng(seed)
    filled = prep(shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(30))
    # Within the towns' growth since 1870 the ground was open before.
    grown = prep(shapely.union_all([shapely.Point(place.spot(c["at"])).buffer(c["radius"] + 700) for e in geography["later"] for c in e["circles"]]))
    first, last = (place.year(y) for y in geography["village"]["years"])
    cells: dict[tuple[int, int], int] = {}
    out = []
    shapely.prepare(site)
    for b in standing:
        at = b.shape.centroid
        if b.start < 1930 or not 40 < b.shape.area < 400 or b.kind in ("mosque", "farm", "hall") or rng.random() > 0.06:
            continue
        if site.contains(at) or filled.contains(at) or grown.contains(at) or at.y < -5000 and at.x < -3000:
            continue
        cell = (int(at.x // 1000), int(at.y // 1000))
        if cell not in cells:
            cells[cell] = int(rng.integers(first, last))
        start = cells[cell] + int(rng.integers(0, 60))
        if b.start - start >= 20:
            out.append(Building(shapely.affinity.scale(shapely.Polygon(b.shape.exterior), 0.85, 0.85), "mudbrick", rng.uniform(3, 4.2), start, b.start, seed=int(rng.integers(1, 32000)), paved=False))
    return out
