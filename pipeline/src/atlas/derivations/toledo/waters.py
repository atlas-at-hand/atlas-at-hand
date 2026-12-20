"""The Tagus and the lakes of Toledo in every age.

Today's water is OpenStreetMap's. The Tagus runs in its gorge around the rock as it has since before the town, and the
map keeps today's river in every age. Ponds and pits away from the river are taken as modern, from 1960, which is an
estimate; the reservoirs that content/toledo/geography.yaml lists under `dug` hold water from the year they were filled.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.madrid.waters import lakes
from atlas.importers.osm import Feature

# Smaller ponds would be specks.
SMALLEST = 2500
# Ponds and gravel pits beside the river from this year on.
PONDS = 1960


def today(inland: list[shapely.Polygon]) -> BaseGeometry:
    """The Tagus and the larger ponds, lakes and reservoirs."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return shapely.union_all([p for p in inland if p.area > SMALLEST]).intersection(window)


def river(features: list[Feature], now: BaseGeometry) -> BaseGeometry:
    """The Tagus alone: the water along its line."""
    line = shapely.union_all([place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river"
                              and f.tags.get("name") == "Río Tajo"])
    near = line.buffer(30)
    return shapely.union_all([p for p in shapely.get_parts(now) if p.intersects(near) and p.intersection(near).area > 0.3 * min(p.area, 5000)])


def waters(geography: dict, features: list[Feature], now: BaseGeometry) -> Waters:
    """Today's water, the Tagus alone until the ponds, and everything but the reservoirs until each was filled."""
    tagus = river(features, now)
    dug = lakes(geography, features)
    ages = []
    for until in sorted({PONDS} | {year for year, _ in dug}):
        water = tagus if until <= PONDS else now
        ages.append((until, water.difference(shapely.union_all([shape for year, shape in dug if year >= until]))))
    return Waters(now, ages)
