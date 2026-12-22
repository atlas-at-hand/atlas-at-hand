"""The Tigris at Nineveh in its old bed and in today's, the Khosr, and the canal and moats of the Assyrians.

In the time of Sennacherib the Tigris ran along the western wall of the city. Today it runs up to 1.5 kilometres farther west,
below the hill of Mosul. Above and below the city both beds are the same. When it moved is not known;
content/nineveh/geography.yaml says which year is drawn. Today's river is OpenStreetMap's.
"""

from __future__ import annotations

import shapely
from shapely import ops
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.river import course
from atlas.derivations.babylon.river import today as todays
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature


def today(features: list[Feature], inland: list[shapely.Polygon], geography: dict) -> tuple[BaseGeometry, BaseGeometry]:
    """The Tigris of today, and all water of today that is large enough to read as water, with the Khosr."""
    river, whole = todays(features, inland)
    now = [shape for shape, _, end in streams(features, geography) if end >= place.NOW]
    return river, shapely.union_all([whole, *now])


def _year(value: str | int) -> int:
    return place.here().first if value == "first" else place.year(value)


def streams(features: list[Feature], geography: dict) -> list[tuple[BaseGeometry, int, int]]:
    """The Khosr, along OpenStreetMap's lines or points of its own, with the years it ran there."""
    window = shapely.box(-place.HALF - 200, -place.HALF - 200, place.HALF + 200, place.HALF + 200)
    lines = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and "waterway" in f.tags}
    out = []
    for entry in geography["river"]["streams"]:
        if "osm" in entry:
            line = shapely.union_all([lines[i] for i in entry["osm"]]).intersection(window)
            # The last of them runs on to today's river, which was not there before the river moved.
            end = shapely.Point(place.spot(entry["until"]))
            pieces = []
            for part in shapely.get_parts(shapely.line_merge(line)):
                if part.distance(end) < 60:
                    # Its mouth is the end nearer to today's river, in the south-west.
                    part = part if part.coords[0][1] > part.coords[-1][1] else part.reverse()
                    part = ops.substring(part, 0, part.project(end))
                pieces.append(part)
            shape = shapely.union_all(pieces).buffer(entry["width"] / 2)
        else:
            shape = course([[*p, entry["width"]] for p in entry["points"]])
        out.append((shape, _year(entry["from"]), _year(entry["to"])))
    return out


def old_bed(geography: dict, river: BaseGeometry) -> BaseGeometry:
    """The river of the Assyrians: today's bed above and below the city, and the old one between."""
    old = geography["river"]["old"]
    (east, top), (_, low) = place.spot(old["leaves"]), place.spot(old["joins"])
    above = river.intersection(shapely.box(-place.HALF, top, east, place.HALF))
    below = river.intersection(shapely.box(-place.HALF, -place.HALF, place.HALF, low))
    return shapely.union_all([rough(course(old["points"]), 5.0, 260), above, below]).buffer(8).buffer(-8)


def waters(features: list[Feature], geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which the river moved, or a canal or a moat came or went."""
    entry = geography["river"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    bed, moved = old_bed(geography, river), place.year(entry["old"]["until"])
    lines = [(rough(course([[*p, c["width"]] for p in c["points"]]), min(3.0, c["width"] / 8), 160), place.year(c["from"]), place.year(c["to"])) for c in entry["canals"]]
    lines += streams(features, geography)
    # Today's ponds and basins came with the city of our time.
    rest = whole.difference(shapely.union_all([river, *(shape for shape, _, end in lines if end >= place.NOW)]))
    turns = sorted({moved, entry["ponds_from"]} | {y for _, start, end in lines for y in (start, end) if place.here().first < y < place.NOW})
    ages = []
    for at, then in zip([place.here().first, *turns], turns, strict=False):
        parts = [bed if at < moved else river, *(shape for shape, start, end in lines if start <= at < end)]
        if at >= entry["ponds_from"]:
            parts.append(rest)
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    return Waters(whole.intersection(window), ages)
