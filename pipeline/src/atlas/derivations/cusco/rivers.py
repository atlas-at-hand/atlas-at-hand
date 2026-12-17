"""The Saphy, the Tullumayo and the Huatanay in every age: streams, then Inca channels of stone, then covered.

content/cusco/geography.yaml has their courses as lines with widths and the years each lay open, drawn by hand along
today's streets that cover them. Today's open water is the Huatanay below the Huancaro, which OpenStreetMap has as a
line, and the few ponds that are large enough to read as water.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller ponds would be specks.
SMALLEST = 3000
# The width of the Huatanay's open channel today, in metres.
HUATANAY = 10.0
# Until its channel through the city was finished in 1944 (Coronado and Apaza 2017), the Huatanay wound across the valley
# floor in a wider bed of gravel. How far it wound is an estimate.
CHANNELLED = 1944


def today(features: list[Feature], inland: list[shapely.Polygon]) -> BaseGeometry:
    """The open Huatanay and the larger ponds."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river"
             and f.tags.get("name") == "Huatanay" and not f.tags.get("tunnel")]
    river = shapely.union_all([line.buffer(HUATANAY / 2, cap_style="flat") for line in lines])
    return shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)]).intersection(window)


def course(entry: dict) -> BaseGeometry:
    """A channel of the geography. A natural stream winds a little, and a channel of stone keeps its width."""
    shape = place.line(entry["points"]).buffer(entry["width"] / 2, cap_style="round", quad_segs=4)
    if entry.get("natural"):
        shape = rough(shape.buffer(1.5), 2.5, 60)
    return shape


def winding(now: BaseGeometry) -> BaseGeometry:
    """The Huatanay before its channel: today's course, wider and winding, without the ponds."""
    river = shapely.union_all([part for part in shapely.get_parts(now) if part.length > 4 * part.area ** 0.5])
    return rough(rough(river.buffer(3), 22, 260), 3, 40)


def waters(geography: dict, now: BaseGeometry) -> Waters:
    """Today's water, and all water until each year in which a channel was dug, opened or covered."""
    channels = [(place.year(c["from"]), place.year(c["to"]), course(c)) for c in geography["rivers"]]
    edges = sorted({year for start, end, _ in channels for year in (start, end) if place.here().first < year < place.NOW} | {CHANNELLED})
    old = winding(now)
    ages = []
    for until in edges:
        # The water of the years just before `until`.
        shapes = [shape for start, end, shape in channels if start < until <= end]
        ages.append((until, shapely.union_all([old if until <= CHANNELLED else now, *shapes])))
    return Waters(now, ages)
