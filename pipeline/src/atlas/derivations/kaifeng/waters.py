"""The rivers, canals, pools and floods of Kaifeng through time.

Today's outlines are OpenStreetMap's. `waters` in content/kaifeng/geography.yaml says which of them came or went in
which year, and draws the water that is gone, such as the Bian canal and the Jinming Pool, as areas or as lines with a
width. Entries with `flood` are the floods that buried the city, each water for a year or less: the map shows them as
water in the years given. Entries with `silt` carry the Yellow River's water, which the map draws brown.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# The last years of the floods' pictures, which the city's houses do not keep out of (__init__.py), and the water heavy
# with the Yellow River's silt in any age, which the map draws brown (`silt` in an entry).
FLOODS: set[int] = set()
SILT: list[BaseGeometry] = []


def flood(until: int) -> bool:
    return until in FLOODS


def _shape(feature: Feature) -> BaseGeometry:
    return shapely.make_valid(place.plane(feature.shape))


def waters(features: list[Feature], geography: dict, inland: list[BaseGeometry]) -> shores.Waters:
    FLOODS.clear()
    SILT.clear()
    by_id = {f.id: f for f in features if f.tags.get("natural") == "water" or f.tags.get("waterway")}
    entries, named = [], []
    for entry in geography["waters"]["entries"]:
        if "area" in entry:
            shape = place.area(entry["area"])
        elif "points" in entry:
            shape = place.line(entry["points"]).buffer(entry["width"] / 2, cap_style="flat")
        else:
            if missing := [i for i in entry["osm"] if i not in by_id]:
                raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
            parts = [_shape(by_id[i]) for i in entry["osm"]]
            named += parts
            shape = shapely.union_all(parts)
        if "reach" in entry:
            shape = shape.buffer(entry["reach"]).buffer(-entry["reach"] / 2).buffer(entry["reach"] / 2)
        if "dry" in entry:
            # Rises that stayed above a flood, such as the walls of a city that kept the water out.
            shape = shape.difference(shapely.union_all([place.area(a) for a in entry["dry"]]))
        entries.append((place.year(entry["from"]), place.year(entry.get("to", "now")), shape, bool(entry.get("flood"))))
        if entry.get("silt"):
            SILT.append(shape)
    rest = shapely.union_all(inland).difference(shapely.union_all(named).buffer(2))
    entries.append((place.year(geography["waters"]["others"]), place.NOW, rest, False))
    # A picture for the years before each change: the map shows it in the years before its `until`.
    changes = sorted({year for start, end, _, _ in entries for year in (start, end) if place.here().first < year < place.NOW})
    ages = []
    for until in changes:
        whole = shapely.union_all([s for start, end, s, _ in entries if start < until <= end])
        ages.append((until, whole.buffer(2).buffer(-2)))
        if any(is_flood and start < until <= end for start, end, _, is_flood in entries):
            FLOODS.add(until)
    return shores.Waters(shapely.union_all(inland), ages)
