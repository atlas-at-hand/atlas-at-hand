"""The bridges over the Moskva and the Yauza: those that are gone, drawn by hand, and every one of today's from OpenStreetMap.

Today's take their year from content/moscow/geography.yaml by name, and else that of the road or railway they carry, so
that no road ends at the water's edge.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import landmarks, place
from atlas.importers.osm import Feature

ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary"}
# Bridges without a year of their own: road bridges from the plans of the 1930s on, and railway bridges.
ROAD_FROM, RAIL_FROM = 1960, 1908


def todays(geography: dict, features: list[Feature], river: BaseGeometry) -> list[dict]:
    years = geography["bridge_years"]
    found: dict[tuple[str, bool], list] = {}
    for f in features:
        rail = f.tags.get("railway") == "rail"
        if f.shape.geom_type != "LineString" or not f.tags.get("bridge") or not (rail or f.tags.get("highway") in ROADS):
            continue
        shape = place.plane(f.shape)
        if shape.intersects(river):
            found.setdefault((f.tags.get("name", "") or f.id, rail), []).append(shape)
    out = []
    for (name, rail), pieces in sorted(found.items()):
        for whole in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            if not whole.intersects(river) or whole.length < 25:
                continue
            year = years.get(name, RAIL_FROM if rail else ROAD_FROM)
            out.append({"name": name, "from": year, "to": place.NOW, "width": 12 if rail else 22, "shape": whole, "surface": "concrete" if year > 1930 else "travertine"})
    return out


def lines(geography: dict, features: list[Feature], heights, river: BaseGeometry) -> list[dict]:
    entries = [*geography["bridges"], *todays(geography, features, river)]
    return landmarks.lines({"walls": [], "aqueducts": [], "bridges": entries, "bridge_years": {}}, features, heights, river)
