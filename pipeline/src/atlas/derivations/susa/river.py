"""The rivers of the plain of Susa: the Karkheh in the west, the little Shaur at the foot of the mounds and the Dez in the east, and
today's canals.

OpenStreetMap has them all, some as areas and some as lines, which become strips of the widths in content/susa/geography.yaml.
The beds of the rivers have moved, but nobody has mapped where they lay in each age, so they are today's at all dates. The canals
came with the dam on the Dez, and most ponds later. Ditches between the fields are too narrow to be seen as water.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Water that is smaller than this, in square metres, is a pool or a tank.
SMALLEST = 4000


def lasting(features: list[Feature], river: dict) -> BaseGeometry:
    """The rivers and streams that ran at all dates."""
    areas = [shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("water") in ("river", "stream") and f.shape.geom_type.endswith("Polygon")]
    lines = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and "waterway" in f.tags}
    return shapely.union_all([*areas, *(lines[i].buffer(entry["width"] / 2) for entry in river["streams"] for i in entry["osm"])]).buffer(3).buffer(-3)


def large(features: list[Feature], river: dict) -> BaseGeometry:
    """The middle lines of the large rivers, along which thickets grow."""
    wanted = {i for entry in river["streams"] if entry.get("thicket") for i in entry["osm"]}
    return shapely.union_all([place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type == "LineString"])


def canals(features: list[Feature], width: float) -> list[BaseGeometry]:
    return [place.plane(f.shape).buffer(width / 2) for f in features if f.tags.get("waterway") == "canal" and f.shape.geom_type == "LineString" and not f.tags.get("tunnel")]


def waters(features: list[Feature], inland: list[shapely.Polygon], river: dict) -> tuple[BaseGeometry, Waters]:
    """The rivers, and the water of each age: the rivers alone, then with the canals, and today's with the ponds."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    rivers = lasting(features, river).intersection(window)
    dug = shapely.union_all([rivers, *canals(features, river["canals"]["width"])]).intersection(window)
    ponds = [p for p in inland if p.area > SMALLEST and not rivers.contains(p.representative_point())]
    ages = [(river["canals"]["from"] - 1, rivers), (river["ponds_from"] - 1, dug)]
    return rivers, Waters(shapely.union_all([dug, *ponds]).intersection(window), ages)
