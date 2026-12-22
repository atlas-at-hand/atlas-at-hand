"""The trees around Cahokia: cottonwoods and sycamores by the river, oak and hickory on the bluffs, and today's parks.

The bottom land was mostly wet prairie, which the map draws as grass. How much forest stood when, and how far around the
city it was cut for posts and firewood, is debated and an estimate here: near Monks Mound the bluffs lose most of their
trees in the century after 1050 and have them again after the city emptied.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cahokia import waters
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods, scatter
from atlas.derivations.new_orleans.fabric import above

TREES = {"round": 0.95, "pine": 0.05}
WILD = {"round": 1.0}
# The bluffs rise above this height, in metres. Below it lies the bottom land.
BLUFF = 137.0
# Metres from the river to which its woods reach, and square metres for each tree of a wood.
RIVERSIDE, SPACING = 1_100, 190.0
# Metres from a creek to which its trees reach, and how far around a town its people had cut the woods for fields and fuel.
CREEKSIDE, CLEARED = 55, 350
# Today's parks have trees from the first of these years, and those on cleared ground this many years after the clearing.
PARKS, PLANTED = 1890, 22
# How far around Monks Mound the woods were cut, in metres, from when to when.
CUT, CUT_FROM, CUT_UNTIL = 7_500, 1090, 1360


def plant(green: list, avenues: list, geography: dict, water: BaseGeometry, rivers: BaseGeometry, buildings: list[Building], yards: list,
          heights: ground.Ground) -> tuple[np.ndarray, np.ndarray]:
    """The single trees, and the stands of the woods."""
    trees, woods = Planting(water, buildings, seed=1050), Woods(SPACING)
    rng, add = trees.rng, trees.add
    trees.parks(green, TREES)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(4, 8), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    for shape, start in yards:
        middle = shape.representative_point()
        spread = 700 if np.hypot(middle.x, middle.y) < 9_000 else 900
        for x, y in scatter(shape, max(1, round(shape.area / spread)), rng):
            add(x, y, rng.uniform(7, 15), "round", start + int(rng.integers(5, 40)), place.NOW)
    # Single trees and groves on the prairie of the bottom land.
    trees.country(2_600, WILD)

    high = above(ndimage.gaussian_filter(heights.all, 2.0), BLUFF).simplify(15)
    around = shapely.Point(place.spot([38.6602, -90.0622])).buffer(CUT, 24)
    river = rivers.buffer(RIVERSIDE).difference(high).simplify(15)
    creeks = [waters.shape_of(f, heights.all) for f in geography["fills"] if "swing" in f]
    banks = shapely.union_all([c.buffer(CREEKSIDE) for c in creeks]).difference(shapely.union_all([c.buffer(4) for c in creeks])).difference(high).difference(river)
    for shape, last in ((high, 1850), (river, 1835), (banks, 1860)):
        for piece in place.polygons(shape.difference(around)):
            if piece.area > 8_000:
                woods.close(trees, piece, WILD, -1100, last)
        for piece in place.polygons(shape.intersection(around)):
            if piece.area > 8_000:
                woods.close(trees, piece, WILD, -1100, CUT_FROM)
                woods.close(trees, piece, WILD, CUT_UNTIL, last)
    return after_clearing(trees.all(), geography), before_towns(woods.stands(), geography)


def after_clearing(planted: np.ndarray, geography: dict) -> np.ndarray:
    """The trees of the parks that took the ground of a cleared quarter, planted some years after it was cleared."""
    out = planted.copy()
    for entry in geography["lost"]:
        inside = shapely.contains_xy(place.area(entry["corners"]), out[:, 0], out[:, 1]) & (out[:, 4] >= PARKS)
        out[inside, 4] = np.maximum(out[inside, 4], place.year(entry["to"]) + PLANTED)
    return out[out[:, 5] - out[:, 4] >= 5]


def before_towns(stands: np.ndarray, geography: dict) -> np.ndarray:
    """The stands of the woods, gone where a town came near."""
    ends = stands[:, 7].copy()
    near = [(place.year(step["year"]), shapely.union_all([place.area(a) for a in step["areas"]]).buffer(CLEARED)) for step in geography["growth"]]
    for entry in geography["villages"]:
        if entry.get("kind") != "native":
            began = next(place.year(year) for year, share in entry["levels"] if share > 0)
            near.append((began, shapely.Point(place.spot(entry["at"])).buffer(entry["radius"] + CLEARED / 2)))
    for year, shape in near:
        ends = np.where(shapely.contains_xy(shape, stands[:, 0], stands[:, 1]), np.minimum(ends, year - 2), ends)
    out = stands.copy()
    out[:, 7] = ends
    return out[out[:, 7] - out[:, 6] >= 6]
