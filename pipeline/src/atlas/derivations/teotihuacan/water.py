"""The rivers of the valley and the shore of Lake Texcoco in every age.

The San Juan and the San Lorenzo fill in the rains and run dry in winter. The people of Teotihuacan led them in straight beds through
their city, where they still run. Both are lines on every map, a few metres wide, so content/teotihuacan/geography.yaml gives
each its width, wider than it is, so that it can be seen. The lake lay where the ground is low in the south-west.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.hue.water import Change, changes
from atlas.importers.osm import Feature

# Smaller ponds would show as specks.
SMALLEST = 2500


def _window() -> BaseGeometry:
    return shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)


def today(features: list[Feature], inland: list, geography: dict) -> tuple[BaseGeometry, BaseGeometry]:
    """The rivers of today, those that the map names and those drawn by hand above them, and all water of today."""
    names, width = set(geography["rivers"]["named"]), geography["rivers"]["width"]
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") in ("river", "canal")
             and f.tags.get("name") in names and not f.tags.get("tunnel")]
    drawn = [place.line(r["line"]).buffer(r["width"] / 2, quad_segs=4) for r in geography["rivers"]["drawn"]]
    rivers = shapely.union_all([*(line.buffer(width / 2, quad_segs=4) for line in lines), *drawn]).intersection(_window())
    return rivers, shapely.union_all([rivers, *(p for p in inland if p.area > SMALLEST)]).intersection(_window())


def made(geography: dict, features: list[Feature], whole: BaseGeometry) -> list[Change]:
    """The old bed before the canals, the lake as it shrank, and today's reservoirs before they were dug."""
    return changes({"walls": [], **geography}, features, whole)
