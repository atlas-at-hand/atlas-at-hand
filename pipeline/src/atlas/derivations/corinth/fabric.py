"""The houses of Corinth, its harbours and its villages before today's, of which nobody knows each, so they are estimates
(city/quarters.py).

The areas are drawn by hand in content/corinth/geography.yaml, with the share of their lots built on in each year. The
towns of the different ages lay along other streets, so each of the AGES has lots of its own, and a house of a later age
ends the older one on its ground. The Roman colony's lots lie between the streets of its grid. The houses that stood when
Mummius destroyed the city, or when an earthquake or the war of the 1820s did, became heaps until something was
built there or grass covered them. Where the excavators cleared a quarter, its footings lie open.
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
from atlas.derivations.city.landmarks import replaced
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import FOOTING, ranks

# The styles that share one laying out of lots, oldest first.
AGES = (("hut",), ("greek",), ("roman",), ("byzantine",), ("ottoman",), ("neoclassical", "shack"))
# Mummius, the war of the 1820s and the earthquakes of 1858 and 1928, counted as astronomers do.
FIRES = (-145, 1822, 1858, 1928)
# Houses were built anew when the city changed: the tyrants, the Persian wars, the League, the Romans, the Heruli, the earthquakes, the Normans.
TURNS = (-2150, -649, -479, -337, 80, 270, 375, 540, 1147, 1315, 1690, 1780)
HEAPS = (25, 110)
LOT = 260


def grid(entry: dict) -> list[dict]:
    """The Roman colony's streets as entries of `streets`: parallel lines each way inside its area, but for the forum. Those
    within the late Roman wall lasted longer."""
    x, y = place.spot(entry["at"])
    a = np.radians(entry["bearing"])
    north, east = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    area, walled = place.area(entry["area"]).difference(place.area(entry["open"])), place.area(entry["walled"])
    out = []
    for ahead, across, apart in ((north, east, entry["apart"][0]), (east, north, entry["apart"][1])):
        for i in range(-40, 41):
            middle = np.array([x, y], float) + across * apart * i
            line = shapely.LineString([middle - ahead * 2500, middle + ahead * 2500]).intersection(area)
            for part, until in ((line.difference(walled), entry["to"]), (line.intersection(walled), entry["late"])):
                for piece in shapely.get_parts(part):
                    if piece.length > 25:
                        out.append({"name": "Street of the colony", "from": entry["from"], "to": until, "width": entry["width"], "surface": "stone",
                                    "points": [_latlon(*c) for c in piece.coords]})
    return out


def _latlon(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def closed(streets: list[dict], first: int, last: int) -> BaseGeometry:
    """The streets of some years, which the lots of a town of those years leave free."""
    return shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1, cap_style="flat") for s in streets
                              if place.year(s["from"]) < last and place.year(s["to"]) > first])


def towns(geography: dict, streets: list[dict], heights: ground.Ground, seed: int = 1896) -> list[Building]:
    """Every town of every age, the heaps of the destroyed ones and the footings that the excavators cleared."""
    jobs, shut = [], []
    for age, styles in enumerate(AGES):
        entries = [e for e in geography["towns"] if e["style"] in styles]
        years = [place.year(y) for e in entries for y, share in e["levels"] if share > 0]
        # A street counts for a town if it was there in the middle of the town's years, not only at one end of them.
        shut.append(closed(streets, min(years) + 60, max(years) - 60) if years else shapely.Polygon())
        found = quarters(entries, lot=LOT)
        for quarter, entry in zip(found, entries, strict=True):
            if entry["style"] not in ("roman", "neoclassical"):
                quarter.area = rough(quarter.area, 12, 110)
            jobs.append((quarter, entry["style"], age))
    SHARED.update(jobs=jobs, closed=shut, heights=heights, gardens=geography["gardens"], here=place.here())
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i][0].area.area)
    try:
        with ProcessPoolExecutor(min(len(jobs), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_town, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses: list[Building] = []
    for age in range(len(AGES)):
        own = [house for i, job in enumerate(jobs) if job[2] == age for house in done[i]]
        houses = [*(replaced(houses, own) if houses and own else houses), *own]
    return [*houses, *heaps(houses), *footings(houses, geography["excavated"])]


def _town(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, style, age = SHARED["jobs"][i]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"][age], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT,
                        block=2600 if style in ("roman", "neoclassical") else 1500, lasts=(130, 330), ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]),
                        gap=5.0 if style == "neoclassical" else 2.5)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    if style == "hut":
        # Rooms of mud brick on footings of field stone; the last ones, of the Mycenaean age, a little larger.
        return Building(scaled(0.8 if start < -2000 else 0.88), "mudbrick", rng.uniform(2.5, 3.6), start, end, seed=seed, paved=False)
    if style == "shack":
        return roofed(Building(scaled(0.75), "plastered" if throw < 0.5 else "wooden", rng.uniform(2.6, 3.4), start, end, seed=seed), 0.35)
    if style == "neoclassical":
        return roofed(Building(scaled(0.78), "neoclassical", rng.uniform(4.2, 5.4) if throw < 0.6 else rng.uniform(7.5, 9.2), start, end, seed=seed), 0.42)
    if style == "ottoman":
        # Stone below and plaster above, among gardens, under tiles.
        own = Building(scaled(0.66), "whitewashed" if throw < 0.5 else "plastered" if throw < 0.8 else "mudbrick", rng.uniform(3.2, 6.6), start, end, seed=seed, paved=False)
        return roofed(own, 0.4)
    if style == "byzantine" or start > 640:
        kind = "byzantine" if throw < 0.45 else "house"
        return roofed(Building(courtyard(shape, 4.0) if throw < 0.35 else scaled(0.9), kind, rng.uniform(3, 6.2), start, end, seed=seed), 0.4)
    if start < -650:
        # Single rooms and yards of the first Greeks, each apart from the next.
        return roofed(Building(scaled(0.6), "mudbrick", rng.uniform(2.6, 3.4), start, end, seed=seed, paved=False), 0.6)
    if start < -100:
        # Greek houses: mud brick on stone around a small court, plastered, under Corinth's own tiles.
        kind = "house" if throw < 0.6 else "mudbrick"
        return roofed(Building(courtyard(shape, 4.0) if throw < 0.65 else scaled(0.92), kind, rng.uniform(3.2, 5.8), start, end, seed=seed), 0.38)
    kind = "domus" if throw < 0.4 else "house"
    return roofed(Building(courtyard(shape, 4.8) if throw < 0.65 else scaled(0.95), kind, rng.uniform(3.6, 7), start, end, seed=seed), 0.38)


def heaps(houses: list[Building]) -> list[Building]:
    """The houses that a destruction ended, as low heaps until grass covered them or a new house took the ground."""
    tree = shapely.STRtree([b.shape for b in houses])
    out = []
    for b in houses:
        if not any(fire - 4 <= b.end <= fire + 12 and b.start < fire - 4 for fire in FIRES):
            continue
        rng = np.random.default_rng(b.seed)
        newer = [houses[i].start for i in tree.query(b.shape, predicate="intersects").tolist() if houses[i].start >= b.end]
        end = min([b.end + int(rng.integers(*HEAPS)), *newer])
        if end - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.8, 1.9), b.end, end, seed=b.seed, paved=False))
    return out


def footings(houses: list[Building], excavated: list[dict]) -> list[Building]:
    """The footings of one ancient house on each lot that the excavators cleared, from the year they did."""
    areas = [(prep(place.area(e["area"])), place.year(e["from"])) for e in excavated]
    out: list[Building] = []
    for b in houses:
        year = next((year for area, year in areas if area.contains(b.shape.centroid)), None)
        if year is None or not -900 < b.start < 600:
            continue
        if any(b.shape.distance(o.shape) < 0.5 for o in out):
            continue
        out.append(Building(courtyard(shapely.Polygon(b.shape.exterior), 1.0), "roofless", FOOTING, year, place.NOW, seed=b.seed, paved=False))
    return out


def villages(standing: list[Building], geography: dict, seed: int = 1829) -> list[Building]:
    """An earlier house before many of today's in the villages, from a year drawn for each square kilometre. The young towns had none."""
    rng = np.random.default_rng(seed)
    young = prep(shapely.union_all([place.area(points) for entry in geography["later"] for points in entry["areas"]]))
    ottoman = prep(shapely.union_all([place.area(e["area"]) for e in geography["towns"] if e["style"] == "ottoman"]))
    first, last = (place.year(geography["villages"][key]) for key in ("from", "to"))
    tree = shapely.STRtree([b.shape.centroid for b in standing])
    cells: dict[tuple[int, int], int] = {}
    out = []
    for b in standing:
        at = b.shape.centroid
        if b.shape.area > 400 or b.kind in ("mosque", "farm", "hall", "block") or young.contains(at) or ottoman.contains(at) or rng.random() > 0.4:
            continue
        # Lonely houses are holiday homes and stores of our own time; a village is where many stand close together.
        if len(tree.query(at, predicate="dwithin", distance=90)) < 22:
            continue
        cell = (int(at.x // 1000), int(at.y // 1000))
        if cell not in cells:
            cells[cell] = int(rng.integers(first, last))
        start = cells[cell] + int(rng.integers(0, 90))
        if b.start - start >= 25:
            own = Building(shapely.affinity.scale(shapely.Polygon(b.shape.exterior), 0.8, 0.8), "mudbrick" if rng.random() < 0.6 else "whitewashed", rng.uniform(3, 4.6), start, b.start,
                           seed=int(rng.integers(1, 32000)), paved=False)
            out.append(roofed(own, 0.4))
    return out
