"""The rivers of Pergamon: the Selinus through the town, the Ketios beside the hill, the Kaikos across the plain, and today's reservoir.

They keep today's beds in every age, which OpenStreetMap has as lines. Under the court of the Red Hall the Selinus runs in two tunnels
since Hadrian. The Ketios flowed through its valley along the bed on the excavators' map, until a dam made a lake of it.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.troy.water import beds
from atlas.importers.osm import Feature

# Smaller water of today is a pool, not a lake.
SMALLEST = 3000


def outline(features: list[Feature], name: str) -> BaseGeometry:
    """An area of the map by its id."""
    return next(place.plane(f.shape) for f in features if f.id == name and f.shape.geom_type.endswith("Polygon"))


def ages(geography: dict, features: list[Feature], inland: list[BaseGeometry], lake: BaseGeometry) -> Waters:
    """Today's water, and the whole water until the river was covered and until the valley was dammed."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    covered, valley = geography["covered"], geography["valley"]
    streams = shapely.union_all([*beds(features, geography["rivers"]).values(), place.line(valley["below"]).buffer(10)]).difference(lake)
    old_bed = place.line([p[:2] for p in valley["river"]]).buffer(10)
    # Every pond and reservoir of the map is of the last decades.
    lakes = [p for p in inland if p.area > SMALLEST and not p.intersects(lake.buffer(5))]
    under = place.area(covered["area"])
    open_, before = shapely.union_all([streams, old_bed]), shapely.union_all([streams.difference(under), old_bed])
    now = shapely.union_all([streams.difference(under), lake, *lakes])
    return Waters(now.intersection(window), [(place.year(covered["from"]), open_.intersection(window)), (place.year(valley["until"]), before.intersection(window))])
