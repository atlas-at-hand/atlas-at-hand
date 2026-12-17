"""The rivers, pools and moats of Xi'an through time.

Today's outlines are OpenStreetMap's. `waters` in content/xian/geography.yaml says which of them came or went in which
year, and draws the water that is gone, such as the Wei of the Han and the pools of the palaces, as areas.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# The pictures of the water until each of these years, each the last year before a change.
AGES = (-191, -105, 588, 599, 661, 713, 904, 1369, 1949, 1957, 2004, 2007, 2010)


def _shape(feature: Feature) -> BaseGeometry:
    return shapely.make_valid(place.plane(feature.shape))


def waters(features: list[Feature], geography: dict, inland: list[BaseGeometry]) -> shores.Waters:
    by_id = {f.id: f for f in features if f.tags.get("natural") == "water" or f.tags.get("waterway")}
    entries, named = [], []
    for entry in geography["waters"]["entries"]:
        if "area" in entry:
            shape = place.area(entry["area"])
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
    return shores.Waters(shapely.union_all(inland), ages)
