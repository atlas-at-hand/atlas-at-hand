"""The Ravi at Lahore in every age: under the fort's north wall in Mughal times, and since then farther north-west.

content/lahore/geography.yaml has its channels of each age as lines with widths, drawn by hand. Today's river is
OpenStreetMap's. The ages are joined as for Delhi's Yamuna (delhi/river.py).
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.importers.osm import Feature

# Smaller water of today is ponds and pools, which the map would draw as specks.
SMALLEST = 6000
# Points in the Ravi. OpenStreetMap calls drains and canals rivers too, and only what touches these is the Ravi.
RAVI = ((31.6253, 74.3254), (31.5793, 74.2677), (31.6723, 74.3683), (31.5250, 74.2108))


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The river, and all water of today that is large enough to read as water."""
    rivers = []
    for f in features:
        flowing = f.tags.get("water") == "river" or f.tags.get("waterway") == "riverbank"
        if flowing and f.shape.geom_type.endswith("Polygon"):
            rivers.append(shapely.make_valid(place.plane(f.shape)))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    joined = shapely.union_all(rivers).intersection(window).buffer(3).buffer(-3)
    seeds = [shapely.Point(place.spot(p)) for p in RAVI]
    river = shapely.union_all([p for p in place.polygons(joined) if any(p.buffer(20).contains(s) for s in seeds)])
    return river, shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)])
