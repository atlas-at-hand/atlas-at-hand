"""The Manzanares, its streams and the lakes of Madrid in every age.

Today's water is OpenStreetMap's. Until the river was set between walls, the Manzanares wandered over a wider bed of sand
in the middle of the city; how far it wandered is an estimate. content/madrid/geography.yaml has the streams with the
years they lay open, drawn along the streets that cover them, and the lakes that were dug, with the year they were filled.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller ponds would be specks.
SMALLEST = 2500
# The walls of the river's channel through the city were built from 1914 to about 1925.
CHANNELLED = 1925
# Below this many metres from the middle the old bed was wider; further out the river kept its course.
REACH = 9000


def today(features: list[Feature], inland: list[shapely.Polygon]) -> BaseGeometry:
    """The Manzanares and the larger ponds and lakes."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return shapely.union_all([p for p in inland if p.area > SMALLEST]).intersection(window)


def river(features: list[Feature], now: BaseGeometry) -> BaseGeometry:
    """The Manzanares alone: the water along its line."""
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river"
             and f.tags.get("name") == "Río Manzanares" and not f.tags.get("tunnel")]
    near = shapely.union_all(lines).buffer(25)
    return shapely.union_all([p for p in shapely.get_parts(now) if p.intersects(near) and p.intersection(near).area > 0.5 * min(p.area, 5000)])


def course(entry: dict) -> BaseGeometry:
    """A stream of the geography, winding a little."""
    shape = place.line(entry["points"]).buffer(entry["width"] / 2, cap_style="round", quad_segs=4)
    return rough(shape.buffer(1.5), 2.5, 60)


def wandering(manzanares: BaseGeometry) -> BaseGeometry:
    """The Manzanares before its walls: wider and winding through the city."""
    middle = shapely.Point(0, 0).buffer(REACH)
    inside = manzanares.intersection(middle)
    return shapely.union_all([manzanares, rough(rough(inside.buffer(9), 16, 300), 3, 40)])


def lakes(geography: dict, features: list[Feature]) -> list[tuple[int, BaseGeometry]]:
    wanted = {d["osm"]: d for d in geography["dug"]}
    found = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted.keys() - found.keys():
        raise ValueError(f"OpenStreetMap has no lake {', '.join(sorted(missing))}")
    return [(place.year(d["from"]), found[key].buffer(2)) for key, d in wanted.items()]


def waters(geography: dict, features: list[Feature], now: BaseGeometry) -> Waters:
    """Today's water, and all water until each year in which a stream was covered, a lake dug or the river walled."""
    manzanares = river(features, now)
    channels = [(place.year(c["from"]), place.year(c["to"]), course(c)) for c in geography["rivers"]]
    dug = lakes(geography, features)
    edges = sorted({year for start, end, _ in channels for year in (start, end) if place.here().first < year < place.NOW}
                   | {CHANNELLED} | {year for year, _ in dug})
    old = wandering(manzanares)
    ages = []
    for until in edges:
        shapes = [shape for start, end, shape in channels if start < until <= end]
        water = now if until > CHANNELLED else shapely.union_all([now, old])
        water = water.difference(shapely.union_all([shape for year, shape in dug if year >= until]))
        ages.append((until, shapely.union_all([water, *shapes])))
    return Waters(now, ages)
