"""The houses of ancient Mohenjo-daro and of the villages of its plain, of which nobody knows each, so they are estimates
(city/quarters.py).

About a tenth of the city is dug, and its quarters show the same plan everywhere: straight streets close to north and south
and east and west, lanes between them, and houses of baked brick side by side, their rooms around a court. So every quarter
of content/mohenjo_daro/geography.yaml is cut along the compass, first into blocks by lanes and then into houses, as many of
which stand in each year as the quarter's levels say. A house lasts a few generations, and the next one stands on its walls.
The houses that people left become heaps of brick, until the earth covered them. Where the excavators cleared a quarter, the walls
of its houses stand open from that year on.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, inset
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, quarters

# The great flood in the middle of the city's life and the one that ended its best years, after which houses were built anew
# (Mackay 1938). Their years are estimates.
FLOODS = (-2349, -2099)
# From this year on the city was crowded and poor: large houses were divided, and masonry was careless.
LATE = -2049
# How long a house stood, in years, and how long its ruin can be seen before the earth covers it.
LASTS, HEAPS = (90, 190), (60, 220)
# A block between lanes, in metres each way, and how wide the lanes are.
BLOCK, LANE = (34.0, 52.0), (1.8, 2.8)
# Half the houses stood on 50 to 100 square metres, and most others on up to 150: the middle size, how much it varies, and
# the smallest and largest lot.
LOT, SPREAD, SMALL, LARGE = 98.0, 0.42, 45.0, 420.0
# A lot counts when this share of it lies inside its quarter.
INSIDE = 0.7
# The walls that stand in the excavations: how thick, and how high.
WALL, STANDS = 0.75, (0.9, 3.4)


def towns(geography: dict, closed: BaseGeometry, seed: int = 2500) -> list[Building]:
    """The houses of every quarter in every age, the ruins they became and the walls that the excavators cleared."""
    rng = np.random.default_rng(seed)
    shapely.prepare(closed)
    out: list[Building] = []
    dug = [(prep(place.area(e["area"])), place.year(e["from"]), e["name"]) for e in geography["excavated"]]
    for quarter in quarters(geography["towns"]):
        lots = [shape for shape in plots(quarter.area, rng) if not closed.intersects(shape)]
        for shape, rank in zip(lots, ranks(quarter, lots, rng).tolist(), strict=True):
            houses = [house(shape, a, b, rng) for start, end in quarter.spans(rank, rng) for a, b in lives(start, end, rng)]
            if not houses:
                continue
            out += houses
            last = max(houses, key=lambda b: b.end)
            out.append(Building(shape, "ruin", rng.uniform(0.8, 2.0), last.end, last.end + int(rng.integers(*HEAPS)), seed=last.seed, paved=False))
            middle = shape.centroid
            if year := next((year for area, year, _ in dug if area.contains(middle)), None):
                out += [Building(room, "harappan", rng.uniform(*STANDS), year, place.NOW, seed=last.seed) for room in rooms(shape, rng)]
    return out


def plots(area: BaseGeometry, rng: np.random.Generator) -> list[shapely.Polygon]:
    """The lots of a quarter, along the compass: blocks between lanes, and houses side by side in them."""
    shapely.prepare(area)
    out = []
    for part in place.polygons(area):
        for block in _cut(part.bounds, lambda w, d: w <= BLOCK[1] and d <= BLOCK[1] * 1.6, rng, LANE):
            if not part.intersects(shapely.box(*block)):
                continue
            for lot in _cut(block, None, rng, (0.0, 0.0)):
                shape = shapely.box(*lot)
                if shape.area >= SMALL * 0.6 and part.intersection(shape).area >= INSIDE * shape.area:
                    out.append(shape)
    return out


def _cut(bounds: tuple[float, float, float, float], done, rng: np.random.Generator, gap: tuple[float, float]) -> list[tuple[float, float, float, float]]:
    """A rectangle cut again and again across its longer side, with a gap between the halves, until its pieces are `done`, or
    as large as a house."""
    waiting, out = [bounds], []
    while waiting:
        x0, y0, x1, y1 = waiting.pop()
        w, d = x1 - x0, y1 - y0
        if done(w, d) if done else w * d < float(np.clip(LOT * np.exp(rng.normal(0, SPREAD)) * 1.35, SMALL * 1.4, LARGE)):
            out.append((x0, y0, x1, y1))
            continue
        half = rng.uniform(*gap) / 2 if gap[1] else 0.0
        if w > d:
            at = x0 + w * rng.uniform(0.38, 0.62)
            waiting += [(x0, y0, at - half, y1), (at + half, y0, x1, y1)]
        else:
            at = y0 + d * rng.uniform(0.38, 0.62)
            waiting += [(x0, y0, x1, at - half), (x0, at + half, x1, y1)]
    return out


def ranks(quarter: Quarter, lots: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
    """A rank for each lot: by chance, and higher near the edge, so that a quarter fills from its middle and empties towards it."""
    if not lots:
        return np.empty(0)
    away = shapely.distance(quarter.area.boundary, shapely.centroid(lots))
    edge = np.clip(1 - away / 90, 0, 1)
    return np.clip(0.75 * rng.random(len(lots)) + 0.3 * edge, 0, 0.995)


def lives(start: int, end: int, rng: np.random.Generator) -> list[tuple[int, int]]:
    """The houses that stood on a lot one after another."""
    out = []
    while end - start >= 12:
        until = min(end, start + int(rng.integers(*LASTS)))
        for flood in FLOODS:
            if start < flood - 25 < until:
                until = flood + int(rng.integers(0, 40))
        until = min(until, end)
        out.append((start, until))
        start = until
    return out


def house(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of baked brick: small ones of one floor or two under one roof, larger ones around a court."""
    seed = int(rng.integers(1, 32000))
    late = start >= LATE
    two = rng.random() < (0.3 if late else 0.55 if shape.area > 90 else 0.4)
    height = rng.uniform(6.0, 7.2) if two else rng.uniform(3.2, 4.2)
    kind = "mudbrick" if rng.random() < (0.25 if late else 0.08) else "harappan"
    return Building(courtyard(shape, 3.6) if shape.area > 125 else shape, kind, height, start, end, seed=seed)


def rooms(shape: shapely.Polygon, rng: np.random.Generator) -> list[shapely.Polygon]:
    """The walls of a house as the excavators left them: a ring around each room, without a roof."""
    out = []
    waiting = [shape.bounds]
    while waiting:
        x0, y0, x1, y1 = waiting.pop()
        w, d = x1 - x0, y1 - y0
        if w * d > 60 and max(w, d) > 7:
            cut = rng.uniform(0.35, 0.65)
            waiting += [(x0, y0, x0 + w * cut, y1), (x0 + w * cut, y0, x1, y1)] if w > d else [(x0, y0, x1, y0 + d * cut), (x0, y0 + d * cut, x1, y1)]
            continue
        ring = np.array(shapely.geometry.polygon.orient(shapely.box(x0, y0, x1, y1)).exterior.coords)[:-1]
        if min(w, d) > 2.6 * WALL:
            out.append(shapely.Polygon(ring, [inset(ring, WALL)[::-1]]))
    return out


def villages(geography: dict, closed: BaseGeometry, seed: int = 1911) -> list[Building]:
    """The villages of the plain: compounds of mud brick around yards, on ground that rose with their own rubble. Those of the
    city's time and the long ages after it are made up, and those with a name of today stand where it lies."""
    rng = np.random.default_rng(seed)
    shapely.prepare(closed)
    out = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        reach = entry["radius"] * float(np.clip(rng.lognormal(0, 0.25), 0.6, 1.5))
        blob = rough(shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(x, y).buffer(reach, 8), rng.uniform(1.0, 1.5), rng.uniform(0.65, 0.95)), rng.uniform(0, 180)),
                     reach * 0.18, reach * 1.6)
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        quarter = Quarter(entry["name"], blob, years, np.array([share for _, share in entry["levels"]], float), 300)
        turn = rng.uniform(0, 90)
        middle = blob.centroid
        lots = [shapely.affinity.rotate(shape, turn, origin=middle) for shape in _yards(shapely.affinity.rotate(blob, -turn, origin=middle), rng)]
        lots = [shape for shape in lots if not closed.intersects(shape)]
        # A village is small, and has houses everywhere from its first year.
        for shape, rank in zip(lots, ((rng.permutation(len(lots)) + 0.5) / max(len(lots), 1)).tolist(), strict=True):
            for start, end in quarter.spans(rank, rng):
                start, end = max(start, place.here().first - 1), min(end, int(years[-1]))
                if end >= years[-1] and quarter.shares[-1] > 0:
                    end = place.NOW
                while end - start >= 12:
                    until = min(end, start + int(rng.integers(70, 160)))
                    out.append(_compound(shape, start, until if end - until > 30 else end, rng))
                    start = until if end - until > 30 else end
    return out


def _yards(area: BaseGeometry, rng: np.random.Generator) -> list[shapely.Polygon]:
    out = []
    for part in place.polygons(area):
        for x0, y0, x1, y1 in _cut(part.bounds, lambda w, d: w * d < 420, rng, (2.5, 6.0)):
            shape = shapely.box(x0, y0, x1, y1)
            if shape.area > 60 and part.intersection(shape).area > 0.6 * shape.area:
                out.append(shape)
    return out


def _compound(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of mud brick along one side of its walled yard."""
    seed = int(rng.integers(1, 32000))
    if rng.random() < 0.3 and shape.area > 150:
        return Building(courtyard(shape, 3.4), "mudbrick", rng.uniform(2.6, 3.6), start, end, seed=seed, paved=False)
    part = shapely.affinity.scale(shape, rng.uniform(0.5, 0.85), rng.uniform(0.35, 0.6), origin=shape.exterior.coords[int(rng.integers(0, 4))])
    return Building(shapely.geometry.polygon.orient(part), "mudbrick", rng.uniform(2.6, 3.8), start, end, seed=seed, paved=False)
