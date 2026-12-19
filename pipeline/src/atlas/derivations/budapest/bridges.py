"""The bridges over the Danube: those that are gone, drawn by hand, and every one of today's from OpenStreetMap.

Today's take their years from content/budapest/geography.yaml by name: one year, or the spans between which a bridge
stood, as the bridges blown up in 1944 and 1945 came back years apart. Without a name a road bridge counts from 1960 and
a railway bridge from 1900. The Chain Bridge and the Elisabeth Bridge are landmarks of their own (landmarks.yaml).
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import landmarks, place
from atlas.importers.osm import Feature

ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified"}
ROAD_FROM, RAIL_FROM = 1960, 1900
# Drawn as landmarks, with their decks and towers.
DRAWN = ("lánchíd", "Lánchíd", "Erzsébet híd")


def spans(value) -> list[tuple[int, int]]:
    if isinstance(value, list):
        return [(place.year(a), place.year(b)) for a, b in value]
    return [(place.year(value), place.NOW)]


def todays(geography: dict, features: list[Feature], river: BaseGeometry) -> list[dict]:
    years = geography["bridge_years"]
    found: dict[tuple[str, bool], list] = {}
    for f in features:
        rail = f.tags.get("railway") == "rail"
        name = f.tags.get("name", "")
        if f.shape.geom_type != "LineString" or not f.tags.get("bridge") or not (rail or f.tags.get("highway") in ROADS) or any(d in name for d in DRAWN):
            continue
        shape = place.plane(f.shape)
        if shape.intersects(river):
            found.setdefault((name or f.id, rail), []).append(shape)
    out = []
    for (name, rail), pieces in sorted(found.items()):
        for whole in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            if not whole.intersects(river) or whole.length < 25:
                continue
            for start, end in spans(years.get(name, RAIL_FROM if rail else ROAD_FROM)):
                out.append({"name": name, "from": start, "to": end, "width": 12 if rail else 24, "shape": whole, "surface": "concrete" if start > 1930 else "travertine",
                            "span": 90 if start > 1870 else 40})
    return out


def lines(geography: dict, features: list[Feature], heights, river: BaseGeometry) -> list[dict]:
    entries = [*geography["bridges"], *todays(geography, features, river)]
    return landmarks.lines({"walls": [], "aqueducts": [], "bridges": entries, "bridge_years": {}}, features, heights, river)
