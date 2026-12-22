"""The Irrawaddy, the Myitnge, the lakes and the moats around Mandalay today. What came or went is in hue/water.py."""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# Smaller water of today is tanks and fish ponds, which would show as specks.
SMALLEST = 2500
FLOWING = ("river", "canal", "stream")


def today(features: list[Feature], inland: list) -> tuple[BaseGeometry, BaseGeometry]:
    """The rivers, and all water of today that is large enough to read as water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    shapes = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features
              if f.tags.get("natural") == "water" and f.tags.get("water") in FLOWING and f.shape.geom_type.endswith("Polygon")]
    rivers = shapely.union_all(shapes).buffer(2).buffer(-2)
    whole = shapely.union_all([rivers, *(p for p in inland if p.area > SMALLEST)])
    return rivers, shores.without_specks(whole.intersection(window).buffer(2).buffer(-2))
