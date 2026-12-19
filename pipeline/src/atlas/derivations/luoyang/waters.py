"""The rivers, pools and moats of Luoyang through time.

Today's outlines are OpenStreetMap's. `waters` in content/luoyang/geography.yaml says which of them came or went in which
year, and draws the water that is gone, such as the Luo of the Tang and of the Han, as areas. Where OpenStreetMap has
only the middle line of a river, it is drawn as a strip of the width the entry gives, east or west of a longitude
where the entry says so.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# The pictures of the water until each of these years, each the last year before a change.
AGES = (605, 959, 999, 1152, 1299, 1949, 2017)


def _shape(feature: Feature) -> BaseGeometry:
    return shapely.make_valid(place.plane(feature.shape))


def waters(features: list[Feature], geography: dict, inland: list[BaseGeometry]) -> shores.Waters:
    by_id = {f.id: f for f in features if f.tags.get("natural") == "water" or f.tags.get("waterway")}
    entries, named, strips = [], [], []
    for entry in geography["waters"]["entries"]:
        if "area" in entry:
            shape = place.area(entry["area"])
        elif "line" in entry:
            if entry["line"] not in by_id:
                raise ValueError(f"OpenStreetMap has no river {entry['line']}")
            shape = _shape(by_id[entry["line"]]).buffer(entry["width"] / 2)
            # A part of the river only, east or west of a longitude.
            west, east = (place.spot([place.here().lat, entry[key]])[0] if key in entry else edge for key, edge in (("east_of", -1e6), ("west_of", 1e6)))
            shape = shape.intersection(shapely.box(west, -1e6, east, 1e6))
            strips.append(shape)
        else:
            if missing := [i for i in entry["osm"] if i not in by_id]:
                raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
            parts = [_shape(by_id[i]) for i in entry["osm"]]
            named += parts
            shape = shapely.union_all(parts)
        if "reach" in entry:
            shape = shape.buffer(entry["reach"]).buffer(-entry["reach"] / 2).buffer(entry["reach"] / 2)
        entries.append((place.year(entry["from"]), place.year(entry.get("to", "now")), shape))
    rest = shapely.union_all(inland).difference(shapely.union_all(named).buffer(2))
    entries.append((place.year(geography["waters"]["others"]), place.NOW, rest))
    ages = []
    for until in AGES:
        whole = shapely.union_all([s for start, end, s in entries if start <= until < end])
        ages.append((until, whole.buffer(2).buffer(-2)))
    # Today's water holds the rivers that OpenStreetMap has only as lines.
    return shores.Waters(shapely.union_all([*inland, *strips]), ages)


def of(geography: dict, name: str) -> BaseGeometry:
    """A water that is gone, drawn by hand, by its name."""
    return place.area(next(e["area"] for e in geography["waters"]["entries"] if e["name"] == name))
