"""Trees of Sparta's valley: the woods of Taygetos, planes along the rivers, oaks and olives of every age, and the orange groves of the plain.

Nobody mapped trees of the past, so where each stands is chance. Today's woods and groves are the map's. The woods of the mountain
stand in every age, thinner where people cut them, since no source read here says how far they reached. Oranges came to fill the valley in the 20th century, so
each grove of the plain takes a year between 1915 and 1980 by chance, and olives stood there before.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods
from atlas.derivations.delhi.trees import dry
from atlas.derivations.delphi.trees import outlines
from atlas.derivations.sparta.fabric import slope
from atlas.importers.osm import Feature

GROUPS = 9_000
# The two main streets of the new town, one with palms since 1930, by the start of their names on the map.
PALMS, SHADE = "Κωνσταντίνου Παλαιολόγου", "Λυκούργου"
# Square metres for each tree in the woods of the mountain and in a grove.
WOOD, GROVE = 150.0, 90.0
# Above this height firs and black pines grow, and above the second one nothing does.
FIRS, BARE = 1000.0, 1850.0
# Below this height a grove is one of oranges.
ORANGES = 245.0
STEEP = 0.8


def plant(features: list[Feature], green: list, waters, streams: list[shapely.LineString], buildings: list[Building], standing: list[Building], town: BaseGeometry, roads: list[shapely.Polygon], heights) -> tuple[np.ndarray, np.ndarray]:
    """The single trees, and the stands of the woods and groves."""
    trees, woods, groves = Planting(waters.today, buildings, seed=1249), Woods(WOOD), Woods(GROVE)
    rng = trees.rng
    now, first = place.NOW, place.here().first
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    mapped = shapely.union_all(outlines(features, "natural", "wood") + outlines(features, "landuse", "forest")).intersection(window)
    for part in place.polygons(mapped):
        if part.area < 4000:
            continue
        # A wood that climbs from the olives to the firs changes on the way, so it is planted in squares.
        for piece in _squares(part, 700):
            at = piece.representative_point()
            z = float(heights.at(at.x, at.y)[0])
            if z < BARE:
                kinds = {"spruce": 0.6, "pine": 0.4} if z > FIRS else {"pine": 0.45, "round": 0.55} if z > 550 else {"round": 0.7, "pine": 0.3}
                woods.close(trees, piece, kinds, first, now + 60, (8, 16) if z > FIRS else (6, 12))
    orchard = shapely.union_all(outlines(features, "landuse", "orchard")).intersection(window).difference(mapped)
    for part in place.polygons(orchard):
        if part.area < 700:
            continue
        for piece in _squares(part, 400):
            at = piece.representative_point()
            orange = float(heights.at(at.x, at.y)[0]) < ORANGES and slope(heights, np.array([at.x]), np.array([at.y]), 30.0)[0] < 0.06 and rng.random() < 0.6
            if orange:
                groves.close(trees, piece, {"round": 1.0}, int(rng.integers(1915, 1980)), now + 60, (3.2, 4.6))
            else:
                groves.close(trees, piece, {"olive": 1.0}, int(rng.integers(1700, 1930)), now + 60, (4, 6.5))
    # The map knows few of the groves that cover the valley today, so chance plants the rest of its level ground, square by square.
    taken = [part for shape in (mapped, orchard, town, waters.today.buffer(15)) for whole in place.polygons(shape) for part in _squares(whole, 500)] + roads
    near = shapely.STRtree(taken)
    for west in np.arange(-place.HALF, place.HALF, 210):
        for south in np.arange(-place.HALF, place.HALF, 170):
            x, y = west + 105 + rng.uniform(-20, 20), south + 85 + rng.uniform(-20, 20)
            z, tilt = float(heights.at(x, y)[0]), slope(heights, np.array([x]), np.array([y]), 60.0)[0]
            if z > 480 or tilt > 0.22 or rng.random() > (0.72 if tilt < 0.06 else 0.4):
                continue
            block = shapely.affinity.rotate(shapely.box(x - rng.uniform(55, 100), y - rng.uniform(45, 80), x + rng.uniform(55, 100), y + rng.uniform(45, 80)), rng.uniform(-14, 14))
            for part in place.polygons(block.difference(shapely.union_all([taken[i] for i in near.query(block)]))):
                if part.area > 900:
                    orange = z < ORANGES and tilt < 0.06 and rng.random() < 0.55
                    groves.close(trees, part, {"round" if orange else "olive": 1.0}, int(rng.integers(1915, 1980)) if orange else int(rng.integers(1840, 1965)), now + 60, (3.2, 4.6) if orange else (4, 6.5))
    trees.parks([(s, d * 2) for s, d in green if s.area < 60_000 and not mapped.contains(s.centroid)], {"pine": 0.4, "round": 0.35, "cypress": 0.1, "olive": 0.15})

    # Planes, willows and poplars along the rivers and the streams.
    banks = [ring for p in place.polygons(waters.today) for ring in (p.exterior, *p.interiors) if ring.length > 400]
    for line, near, far in [*((ring, 3, 26) for ring in banks), *((line, 3, 12) for line in streams)]:
        for along in np.arange(5, line.length, 15):
            at = line.interpolate(along)
            for _ in range(2):
                a = rng.uniform(0, 2 * np.pi)
                r = rng.uniform(near, far)
                x, y = at.x + np.cos(a) * r, at.y + np.sin(a) * r
                if rng.random() < 0.55 and not shapely.contains_xy(town, x, y):
                    trees.add(x, y, rng.uniform(6, 15), "round", first + int(rng.integers(0, 60)), now + 60)

    # Oaks, pines and olives over the hills and the valley.
    for shape in (mapped, orchard, town):
        shapely.prepare(shape)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    x, y = spots.T
    level, steep = heights.at(x, y), slope(heights, x, y, 25.0)
    keep = (steep < STEEP) & (level < BARE) & ~shapely.contains_xy(mapped, x, y) & ~shapely.contains_xy(town, x, y)
    for (px, py), z, tilt, grove in zip(spots[keep], level[keep].tolist(), steep[keep].tolist(), shapely.contains_xy(orchard, x, y)[keep].tolist(), strict=True):
        plain = tilt < 0.05
        if plain and rng.random() < 0.4:
            continue
        wild = "spruce" if z > FIRS else "pine" if rng.random() < 0.3 else "round"
        olives = z < 520 and rng.random() < 0.6
        spans = [(first, int(rng.integers(-900, -500)) if plain or olives else int(rng.integers(1650, 1900)), wild)]
        if olives:
            spans += [(int(rng.integers(-750, -350)), int(rng.integers(380, 700)), "olive"), (int(rng.integers(900, 1500)), now if not grove else 1930, "olive")]
        elif plain:
            spans.append((int(rng.integers(500, 800)), int(rng.integers(1300, 1800)), wild))
        if not grove and rng.random() < 0.5:
            spans.append((int(rng.integers(1890, 1970)), now, "olive" if z < 520 and rng.random() < 0.6 else wild))
        for dx, dy in rng.normal(0, 36, (int(rng.integers(4, 10)), 2)):
            for start, end, name in spans:
                if end - start > 40:
                    trees.add(px + dx, py + dy, rng.uniform(4, 6.5) if name == "olive" else rng.uniform(5, 12), name, start, end)
    # Palms along the main avenue, and bitter oranges and mulberries along the other streets.
    for f in features:
        name = f.tags.get("name", "")
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in ("primary", "secondary", "tertiary", "residential", "unclassified", "pedestrian"):
            continue
        line = place.plane(f.shape)
        if line.distance(shapely.Point(-40, 800)) > 1100:
            continue
        palms = name.startswith(PALMS)
        if not palms and not name.startswith(SHADE) and rng.random() > 0.45:
            continue
        for along in np.arange(5, line.length, 14 if palms else 11):
            p, q = line.interpolate(along), line.interpolate(min(along + 1, line.length))
            for side in (-1, 1):
                x, y = p.x - (q.y - p.y) * side * (3.2 if palms else 5), p.y + (q.x - p.x) * side * (3.2 if palms else 5)
                if rng.random() < 0.85:
                    trees.add(x, y, rng.uniform(9, 14) if palms else rng.uniform(3.4, 6), "palm" if palms else "round", 1930 if palms else 1950, now)
    # Fruit trees by the houses of today.
    for b in standing:
        if b.kind in ("plastered", "villa", "neoclassical", "medieval", "polykatoikia") and rng.random() < 0.5:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 16)
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(3, 7), rng.choice(["round", "olive", "cypress"], p=[0.65, 0.25, 0.1]), max(b.start, 1900), now)
    return dry(trees.all(), waters), np.concatenate([woods.stands(), groves.stands()])


def _squares(shape: shapely.Polygon, side: float) -> list[shapely.Polygon]:
    """The parts of an outline in a grid of squares."""
    x0, y0, x1, y1 = shape.bounds
    if max(x1 - x0, y1 - y0) < side * 1.4:
        return [shape]
    shapely.prepare(shape)
    cells = [shapely.box(x, y, x + side, y + side) for x in np.arange(x0, x1, side) for y in np.arange(y0, y1, side)]
    return [p for cell in cells if shape.intersects(cell) for p in place.polygons(shape.intersection(cell)) if p.area > 300]
