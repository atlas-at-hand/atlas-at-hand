"""The ponds, moats, canals and the lost lake of Kyoto through time.

Today's outlines are OpenStreetMap's, and most of them are as old as the city: the rivers, the old ponds of the gardens
and the ponds for watering the fields in the hills. `waters` in content/kyoto/geography.yaml names those that came later
and draws those that are gone: the Ogura pond south of the city, drained from 1933 to 1941, and the pond of the
emperors' garden of Shinsen-en.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# Reservoirs larger than this, in square metres, are the dams of our time. Smaller ones water the fields since long ago.
DAMMED = 50_000


def waters(features: list[Feature], geography: dict, inland: list[BaseGeometry]) -> shores.Waters:
    by_id = {f.id: f for f in features if f.tags.get("natural") == "water" and f.shape.geom_type.endswith("Polygon")}
    entries, named = [], set()
    for entry in geography["waters"]["made"]:
        if missing := [i for i in entry["osm"] if i not in by_id]:
            raise ValueError(f"OpenStreetMap has no water {', '.join(missing)}")
        named |= set(entry["osm"])
        entries.append((place.year(entry["from"]), shapely.union_all([shapely.make_valid(place.plane(by_id[i].shape)) for i in entry["osm"]])))
    kinds = geography["waters"]["kinds"]
    for f in by_id.values():
        kind = f.tags.get("water")
        if f.id in named or kind not in kinds or not f.shape.geom_type.endswith("Polygon"):
            continue
        shape = shapely.make_valid(place.plane(f.shape))
        if kind == "reservoir" and shape.area < DAMMED:
            continue
        entries.append((place.year(kinds[kind]), shape))
    gone = [(place.year(g["from"]), place.year(g["to"]), place.area(g["area"])) for g in geography["waters"]["gone"]]
    today = shapely.union_all(inland)
    made = shapely.union_all([shape for _, shape in entries]).buffer(1)
    always = today.difference(made)
    changes = sorted({year for year, _ in entries} | {end for _, end, _ in gone})
    ages = []
    for change in changes:
        until = change - 1
        whole = shapely.union_all([always, *(s for year, s in entries if year <= until), *(s for start, end, s in gone if start <= until < end)])
        ages.append((until, whole.buffer(2).buffer(-2)))
    return shores.Waters(today, ages)
