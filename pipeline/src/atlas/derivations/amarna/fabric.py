"""The houses of Akhenaten's city, of the towns and villages before and after it, and what was left of them.

The city stood for about fifteen years, too short for the quarters of the other cities (city/quarters.py), whose houses
follow one another over centuries. So it has a layout of its own: the ground of each quarter is cut into large lots. A share of them
are walled estates, each with a house, its higher middle room, sheds, granaries and trees. On the others small houses of
about 120 square metres stand side by side, some of them with a room on the roof. No single one of these houses is evidence of a
house in that place; those whose place is known are landmarks.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.geometry.polygon import orient
from shapely.prepared import prep

from atlas.derivations.caral.fabric import walls
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import box_around, lots
from atlas.derivations.city.shores import Waters
from atlas.derivations.memphis import fabric as memphis

farms, villages = memphis.farms, memphis.villages

# Square metres of a large lot and of a small house, and of a block between alleys.
LOT, SMALL, BLOCK = 950, 122, 5600
# Mud brick without windows, for walls, granaries and what is left of the houses. The style `ruin` has grass on it, and here nothing grows.
PLAIN = "quincha"
# The share of heaps that are still there, and how high the feet of walls stand that excavators cleared, in metres.
STILL, FEET = 0.5, 0.8
# What remains of a town that emptied in these years lies there until today.
EMPTIED = (560, 1300)


@dataclass
class Akhetaten:
    houses: list[Building] = field(default_factory=list)
    # Heaps where houses fell in, and the feet of walls that were laid open.
    ruins: list[Building] = field(default_factory=list)
    # Where the trees of the estates stand: x, y, start, end.
    trees: list[tuple[float, float, int, int]] = field(default_factory=list)


def city(geography: dict, closed: BaseGeometry, seed: int = 1346) -> Akhetaten:
    """Every quarter of the city, with what it left behind."""
    out, before = Akhetaten(), closed
    dug = [(e["name"], prep(place.area(e["area"])), place.year(e["from"])) for e in geography["excavated"]]
    for i, entry in enumerate(geography["city"]):
        rng = np.random.default_rng(seed + i)
        area = place.area(entry["area"])
        for lot in lots(area.difference(before), block=BLOCK, lot=entry.get("lot", LOT), gap=4.5, rng=rng):
            if rng.random() > entry["built"]:
                continue
            start, end = int(rng.integers(entry["grown"][0], entry["grown"][1] + 1)), int(rng.integers(entry["left"][0], entry["left"][1] + 1))
            houses, trees = estate(lot, start, end, rng) if rng.random() < entry["estates"] else (small(lot, start, end, rng), [])
            out.houses += houses
            out.trees += trees
            year = next((year for name, land, year in dug if name == entry["name"] and land.contains(lot.centroid)), None)
            out.ruins += left(houses, year, rng)
        before = before.union(area)
    return out


def estate(lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> tuple[list[Building], list[tuple[float, float, int, int]]]:
    """A house inside a wall, with sheds along it, round granaries and a few trees."""
    seed = int(rng.integers(1, 32000))
    # Walls and granaries have no windows, which the style of the houses has.
    build = lambda shape, height, kind="mudbrick": Building(orient(shape), kind, height, start, end, seed=seed)  # noqa: E731
    outer = clean(lot.buffer(-0.6, join_style="mitre"), 0.3)
    if outer is None or outer.area < 260:
        return small(lot, start, end, rng), []
    inner = shapely.set_precision(outer.buffer(-0.9, join_style="mitre"), 0.01)
    if inner.geom_type != "Polygon":
        return small(lot, start, end, rng), []
    out = [build(shapely.Polygon(outer.exterior, [inner.exterior.coords]), rng.uniform(2.2, 2.9), PLAIN)]
    a, b, _, d = box_around(outer)
    long, wide = float(np.hypot(*(b - a))), float(np.hypot(*(d - a)))
    u, v = (b - a) / long, (d - a) / wide
    side = float(np.clip(np.sqrt(outer.area * rng.uniform(0.2, 0.3)), 10, 27))
    middle = a + u * long * rng.uniform(0.38, 0.62) + v * wide * rng.uniform(0.42, 0.58)
    box = lambda at, w, h: shapely.Polygon([at + u * x * w / 2 + v * y * h / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])  # noqa: E731
    depth = min(side * rng.uniform(0.85, 1.1), wide - 5)
    house = box(middle, side, depth)
    if depth < 7 or not inner.contains(house):
        house = box(np.array(inner.centroid.coords[0]), side * 0.8, depth * 0.8)
        if not inner.contains(house):
            return small(lot, start, end, rng), []
    high, at = rng.uniform(3.6, 4.4), np.array(house.centroid.coords[0])
    out += [build(house, high), build(box(at, side * 0.42, depth * 0.42), high + rng.uniform(1.5, 2.3))]
    shapely.prepare(inner)
    free = house.buffer(1.2)
    # Sheds, kitchens and stables lean on the inside of the wall.
    for _ in range(int(rng.integers(3, 6))):
        spot = np.array(inner.exterior.interpolate(rng.random(), normalized=True).coords[0])
        w, h = rng.uniform(4, 9), rng.uniform(3.2, 4.6)
        shed = box(spot + (at - spot) / max(np.hypot(*(at - spot)), 1) * (max(w, h) / 2 + 0.6), w, h).intersection(inner)
        if shed.geom_type == "Polygon" and shed.area > 9 and not shed.intersects(free):
            out.append(build(shed, rng.uniform(2.3, 3)))
            free = free.union(shed.buffer(0.6))
    x0, y0, x1, y1 = inner.bounds
    silos, trees = int(rng.integers(1, 5)), []
    wanted = silos + int(rng.integers(1, 6))
    for x, y in rng.uniform((x0, y0), (x1, y1), (wanted * 4, 2)):
        spot = shapely.Point(x, y)
        if wanted <= 0:
            break
        if not inner.contains(spot.buffer(1.7)) or free.intersects(spot.buffer(1.6)):
            continue
        wanted -= 1
        free = free.union(spot.buffer(1.7))
        if silos:
            silos -= 1
            out.append(build(spot.buffer(1.4, 3), rng.uniform(2.4, 3.2), PLAIN))
        else:
            trees.append((float(x), float(y), start, end))
    return out, trees


def small(lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """Small houses side by side, with a yard here and there and rooms on some roofs."""
    out = []
    for shape in lots(lot, block=560, lot=SMALL, gap=2.0, rng=rng):
        throw, seed, high = rng.random(), int(rng.integers(1, 32000)), rng.uniform(2.7, 3.6)
        if throw < 0.07:
            continue
        begins = min(start + int(rng.integers(0, 4)), end - 2)
        out.append(Building(shape, "mudbrick", high, begins, end, seed=seed))
        if throw > 0.62:
            a, b, _, d = box_around(shape)
            share, deep = rng.uniform(0.4, 0.6), rng.uniform(0.5, 0.92)
            corner = a + (b - a) * (0.06 if throw < 0.8 else 0.94 - share) + (d - a) * 0.05
            room = shapely.Polygon([corner, corner + (b - a) * share, corner + (b - a) * share + (d - a) * deep, corner + (d - a) * deep]).intersection(shape.buffer(-0.3))
            if room.geom_type == "Polygon" and room.area > 14:
                out.append(Building(orient(room), "mudbrick", high + rng.uniform(1.9, 2.5), begins, end, seed=seed))
    return out


def left(houses: list[Building], dug: int | None, rng: np.random.Generator) -> list[Building]:
    """The heaps that the houses fell into, until the excavators cleared them and left the feet of the walls."""
    out = []
    for b in houses:
        lot = shapely.Polygon(b.shape.exterior)
        if lot.area < 30 or (b.shape.interiors and lot.area > 300):
            continue
        # The rain and the wind have rounded the corners.
        heap = orient(lot.buffer(-1.2, join_style="mitre").buffer(1.9, 2)) if lot.buffer(-1.2, join_style="mitre").geom_type == "Polygon" and lot.area > 60 else lot
        if dug is not None:
            out += [Building(heap, PLAIN, rng.uniform(0.6, 1.3), b.end, dug, seed=b.seed, paved=False),
                    Building(walls(lot), PLAIN, FEET, dug, place.NOW, seed=b.seed, paved=False)]
        elif rng.random() < 0.8:
            until = place.NOW if rng.random() < STILL else int(rng.integers(100, 1900))
            out.append(Building(heap, PLAIN, rng.uniform(0.3, 1.1), b.end, until, seed=b.seed, paved=False))
    return out


def towns(geography: dict, waters: Waters, closed: BaseGeometry) -> list[Building]:
    """Hermopolis, Mallawi and the Roman villages. Where a town emptied and nobody built again, its heaps lie until today."""
    houses = memphis.towns({**geography, "excavated": []}, waters, closed)
    heaps = []
    for b in houses:
        rng = np.random.default_rng(b.seed)
        if EMPTIED[0] <= b.end <= EMPTIED[1] and rng.random() < 0.45:
            heaps.append(Building(shapely.Polygon(b.shape.exterior), PLAIN, rng.uniform(0.9, 2.8), b.end, place.NOW if rng.random() < 0.6 else 1880, seed=b.seed, paved=False))
    return [*houses, *heaps]
