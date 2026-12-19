"""The Yangtze, the lakes and the moats of Nanjing through time.

Today's outlines are OpenStreetMap's. `waters` in content/nanjing/geography.yaml says which of them came or went in
which year, and draws the river of earlier ages as areas, whose islands and sandbanks are areas of land. The Yangtze
ran along the foot of Stone City and Lion Hill, and moved west as it laid down the sand of Hexi and Jiangxinzhou.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# The pictures of the water until each of these years, each the last year before a change.
AGES = (899, 919, 1074, 1289, 1365, 1399, 1404, 1499, 1799, 1979, 2003)


def _shape(feature: Feature) -> BaseGeometry:
    return shapely.make_valid(place.plane(feature.shape))


def waters(features: list[Feature], geography: dict, inland: list[BaseGeometry]) -> shores.Waters:
    by_id = {f.id: f for f in features if f.tags.get("natural") == "water" or f.tags.get("waterway")}
    today = shapely.union_all(inland)
    entries, lands, named = [], [], []
    for entry in geography["waters"]["entries"]:
        years = (place.year(entry["from"]), place.year(entry.get("to", "now")))
        ids = entry.get("osm", []) + entry.get("along", [])
        if missing := [i for i in ids if i not in by_id]:
            raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
        if "area" in entry:
            shape = place.area(entry["area"])
            if entry.get("land"):
                lands.append((*years, shape))
                continue
        elif "along" in entry:
            # Today's water beside the lines named, such as a river drawn as banks and a line along its middle.
            near = shapely.union_all([_shape(by_id[i]).buffer(entry["reach"]) for i in entry["along"]])
            shape = today.intersection(near)
            named.append(shape)
        else:
            parts = [_shape(by_id[i]) for i in entry["osm"]]
            named += parts
            shape = shapely.union_all(parts)
            if "reach" in entry:
                shape = shape.buffer(entry["reach"]).buffer(-entry["reach"] / 2).buffer(entry["reach"] / 2)
        entries.append((*years, shape))
    rest = today.difference(shapely.union_all(named).buffer(2))
    entries.append((place.year(geography["waters"]["others"]), place.NOW, rest))
    ages = []
    for until in AGES:
        whole = shapely.union_all([s for start, end, s in entries if start <= until < end])
        whole = whole.difference(shapely.union_all([s for start, end, s in lands if start <= until < end]))
        ages.append((until, whole.buffer(2).buffer(-2)))
    return shores.Waters(today, ages)
