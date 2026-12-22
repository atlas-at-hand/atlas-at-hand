"""Trees of Delphi and its valley: the woods of Parnassus, the plain of olives, and oaks, pines and cypresses on the slopes.

Today's woods and groves are the map's. Nobody mapped those of the past. The high woods are drawn in every age where they are today. The
plain below was Apollo's from about 590 BCE to the end of antiquity, and Pausanias saw no tree on it, so none stands there then. The olive
groves of today begin between 1560 and 1660, by estimate.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods
from atlas.derivations.delhi.trees import dry
from atlas.importers.osm import Feature

GROUPS = 11_000
# Square metres for each tree in a wood and in a grove. Olives really stand on about 80.
WOOD, GROVE = 85.0, 90.0
# Steeper ground than this, as rise over run, is bare rock.
CLIFF = 0.95
SITES = ((2742, 2470), (3310, 2245), (2090, 2160), (-600, 670), (-2170, -3230), (-8250, 7600), (9950, 2280), (-7340, -9200))


def outlines(features: list[Feature], key: str, value: str) -> list[shapely.Polygon]:
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    shapes = [place.plane(f.shape) for f in features if f.tags.get(key) == value and f.shape.geom_type.endswith("Polygon")]
    return [p for s in shapes for p in place.polygons(shapely.make_valid(s).intersection(window))]


def plant(features: list[Feature], green: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry, sacred: dict, heights) -> tuple[np.ndarray, np.ndarray]:
    """The single trees, and the stands of the woods and groves."""
    trees, woods = Planting(waters.today, buildings, seed=373), Woods(WOOD)
    rng = trees.rng
    now, first = place.NOW, place.here().first
    forests = shapely.union_all(outlines(features, "natural", "wood"))
    for part in place.polygons(forests):
        if part.area > 2000:
            woods.close(trees, part.simplify(4), {"pine": 0.8, "round": 0.2}, first, now + 60, (9, 17))
    groves = Woods(GROVE)
    for part in place.polygons(shapely.union_all(outlines(features, "landuse", "orchard")).difference(forests)):
        groves.close(trees, part, {"olive": 1.0}, int(rng.integers(1560, 1660)), now + 60, (4, 6.5))
    trees.parks([(s, d * 2) for s, d in green if s.area < 60_000 and not forests.contains(s.centroid)], {"pine": 0.5, "round": 0.2, "olive": 0.2, "cypress": 0.1})

    bare = place.area(sacred["area"])
    since, until = place.year(sacred["from"]), place.year(sacred["to"])
    for shape in (town, bare, forests):
        shapely.prepare(shape)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    x, y = spots.T
    level = heights.at(x, y)
    steep = np.hypot(heights.at(x + 25, y) - heights.at(x - 25, y), heights.at(x, y + 25) - heights.at(x, y - 25)) / 50
    keep = (level > 3) & (steep < CLIFF) & ~shapely.contains_xy(town, x, y) & ~shapely.contains_xy(forests, x, y)
    holy = shapely.contains_xy(bare, x, y)
    for (px, py), z, plain in zip(spots[keep], level[keep].tolist(), holy[keep].tolist(), strict=True):
        near = min(np.hypot(px - a, py - b) for a, b in SITES) < 2200
        kind = "pine" if z > 600 and rng.random() < 0.6 else "round"
        spans = [(first, int(rng.integers(-1500, -700)), kind)]
        if plain:
            spans += [(int(rng.integers(-900, -700)), since, "olive"), (until + int(rng.integers(60, 400)), int(rng.integers(1500, 1700)), kind)]
        else:
            again = int(rng.integers(-700, -300))
            spans += [(again, int(rng.integers(1700, 1900)) if rng.random() < 0.7 else now, "olive" if z < 650 and rng.random() < 0.45 else kind)]
            if rng.random() < 0.5:
                spans.append((int(rng.integers(1880, 1960)), now, "olive" if z < 550 and rng.random() < 0.6 else "cypress" if near and rng.random() < 0.3 else kind))
        for dx, dy in rng.normal(0, 36, (int(rng.integers(4, 11 if near else 7)), 2)):
            for start, end, name in spans:
                if end - start > 40:
                    trees.add(px + dx, py + dy, rng.uniform(4, 6.5) if name == "olive" else rng.uniform(5, 12), name, start, end)
    # Trees by the houses of today.
    for b in standing:
        if b.kind in ("plastered", "villa", "medieval") and rng.random() < 0.3:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 16)
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(3, 8), rng.choice(["round", "olive", "cypress"], p=[0.55, 0.3, 0.15]), max(b.start, 1900), now)
    return dry(trees.all(), waters), np.concatenate([woods.stands(), groves.stands()])
