"""The bridges over the Neva, its arms and the canals: those that are gone, drawn by hand, and every one of today's from OpenStreetMap.

Today's take their year from content/st_petersburg/geography.yaml by name. Others take one by rule: those of the old
town are of its first stone bridges, footbridges there a little later, and the rest are of the Soviet years. The
rules are estimates, so that no street ends at the water's edge.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import landmarks, place
from atlas.importers.osm import Feature

ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link", "secondary_link"}
LESSER = {"residential", "unclassified", "living_street", "pedestrian", "service"}
FEET = {"footway", "path", "cycleway"}
# Bridges without a year of their own: road bridges in the old town and outside it, footbridges in the old town, railway bridges.
OLD_FROM, ROAD_FROM, FOOT_FROM, RAIL_FROM = 1790, 1960, 1830, 1900


def todays(geography: dict, features: list[Feature], water: BaseGeometry) -> list[dict]:
    years = geography["bridge_years"]
    old = prep(place.area(geography["old"]))
    found: dict[tuple[str, str], list] = {}
    for f in features:
        road, rail = f.tags.get("highway", ""), f.tags.get("railway") == "rail"
        if f.shape.geom_type != "LineString" or f.tags.get("bridge") in (None, "no") or not (rail or road in ROADS | LESSER | FEET):
            continue
        kind = "rail" if rail else "road" if road in ROADS else "lesser" if road in LESSER else "foot"
        shape = place.plane(f.shape)
        if shape.intersects(water) and (kind != "foot" or old.contains(shape.centroid)):
            found.setdefault((f.tags.get("name", "") or f.id, kind), []).append(shape)
    out = []
    for (name, kind), pieces in sorted(found.items()):
        for whole in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            if not whole.intersects(water) or whole.length < 12:
                continue
            inside = old.contains(whole.centroid)
            year = years.get(name) or (RAIL_FROM if kind == "rail" else FOOT_FROM if kind == "foot" else OLD_FROM if inside else ROAD_FROM)
            width = {"rail": 12, "road": 22, "lesser": 12, "foot": 4}[kind]
            out.append({"name": name, "from": year, "to": place.NOW, "width": width, "shape": whole,
                        "surface": "concrete" if year > 1930 else "travertine"})
    return out


def lines(geography: dict, features: list[Feature], heights, water: BaseGeometry) -> list[dict]:
    entries = [*geography["bridges"], *todays(geography, features, water)]
    return landmarks.lines({"walls": [], "aqueducts": [], "bridges": entries, "bridge_years": {}}, features, heights, water)
