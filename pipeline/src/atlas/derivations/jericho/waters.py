"""The water around Jericho: the Dead Sea, which has fallen since the 1930s, the Jordan with the thicket on its banks, and today's reservoirs.

Nobody mapped the older shores here, so they are the lines on today's ground at the levels that content/jericho/geography.yaml gives (`dead_sea`). The
Jordan is a line in OpenStreetMap, and gets the width that it had before its water was led away, and today's narrower one.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Half the width of the Jordan before the dams of 1964 and since, in metres. Today's is a few metres in truth, but water that narrow does not show.
JORDAN, SMALLER = 16.0, 10.0
DAMS = 1964
# How far from the river its thicket of reeds, tamarisks and poplars reaches, in metres.
BANKS = 330.0
# Reservoirs for the plantations are lined pits of our time. Smaller ones do not show.
PONDS_FROM, SMALLEST = 1980, 900


def _window() -> BaseGeometry:
    return shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)


def jordan(features: list[Feature]) -> BaseGeometry:
    lines = [place.plane(f.shape) for f in features if f.tags.get("waterway") == "river" and f.shape.geom_type == "LineString" and "Jordan" in f.tags.get("name:en", "")]
    return shapely.union_all(lines).intersection(_window())


def thicket(features: list[Feature]) -> BaseGeometry:
    """The green floor of the river's gorge. Its edge does not follow each small bend."""
    return jordan(features).simplify(120).buffer(BANKS).buffer(300).buffer(-300).intersection(_window())


def below(heights: ground.Ground, level: float) -> BaseGeometry:
    """The land that lies lower than a level, on the coarse grid."""
    cells = heights.all.shape[0]
    step = 2 * place.HALF / cells
    found = shapes((heights.all < level).astype(np.uint8), transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF))
    whole = shapely.union_all([shapely.geometry.shape(s) for s, value in found if value == 1])
    return whole.buffer(40).buffer(-80).buffer(40).simplify(12)


def waters(geography: dict, features: list[Feature], inland: list[shapely.Polygon], heights: ground.Ground) -> Waters:
    basin = place.area(geography["dead_sea"]["basin"])
    lake = shapely.union_all([p for p in inland if p.intersects(basin) and p.area > 1e6])
    levels = [(place.year(until), below(heights, level).intersection(basin).union(lake)) for until, level in geography["dead_sea"]["levels"]]
    ponds = shapely.union_all([p for p in inland if SMALLEST < p.area <= 1e6])
    river = jordan(features)

    def whole(year: int) -> BaseGeometry:
        sea = next((shape for until, shape in levels if year < until), lake)
        return shapely.union_all([sea, river.buffer(JORDAN if year < DAMS else SMALLER), *([ponds] if year >= PONDS_FROM else [])]).intersection(_window())

    turns = sorted({until for until, _ in levels} | {DAMS, PONDS_FROM})
    return Waters(whole(place.NOW), [(until, whole(until - 1)) for until in turns])
