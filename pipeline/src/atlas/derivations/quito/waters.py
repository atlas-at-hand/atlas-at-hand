"""The Machángara and the ponds of Quito in every age.

The Machángara runs in a gorge below the city to the south and east, about 10 metres wide, which OpenStreetMap has as a
line. It keeps today's bed in every age; where it runs in a tunnel today it is not drawn. Ponds and reservoirs that
content/quito/geography.yaml lists under `dug` hold water from the year they were made, and the other ponds from 1960,
which is an estimate. The ravines (quebradas) that crossed the colonial city held only small streams, too narrow to draw
as water; fabric.py keeps their beds free of houses until each was filled.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.madrid.waters import lakes
from atlas.importers.osm import Feature

# Smaller ponds would be specks.
SMALLEST = 2500
# Ponds away from the river from this year on.
PONDS = 1960
MACHANGARA = 10.0
# Areas that OpenStreetMap marks as water by mistake: a path up the hill of El Auqui.
NOT_WATER = {"w1384196346"}


def machangara(features: list[Feature]) -> BaseGeometry:
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("waterway") == "river"
             and (f.tags.get("name") or "").replace("í", "i").replace("á", "a").lower() == "rio machangara" and not f.tags.get("tunnel")]
    return shapely.union_all([line.buffer(MACHANGARA / 2, cap_style="flat") for line in lines])


def today(features: list[Feature]) -> BaseGeometry:
    """The open Machángara and the larger ponds and reservoirs."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ponds = [place.plane(f.shape) for f in features if f.id not in NOT_WATER and f.shape.geom_type.endswith("Polygon")
             and f.tags.get("natural") == "water" and f.tags.get("water") not in ("pool", "fountain", "wastewater")]
    ponds = [p for part in ponds for p in place.polygons(part) if p.area > SMALLEST]
    return shapely.union_all([machangara(features), *ponds]).intersection(window)


def waters(geography: dict, features: list[Feature], now: BaseGeometry) -> Waters:
    """Today's water, the river alone until the ponds, and everything but the reservoirs until each was made."""
    river = machangara(features).intersection(now)
    dug = lakes(geography, features)
    ages = []
    for until in sorted({PONDS} | {year for year, _ in dug}):
        water = river if until <= PONDS else now
        ages.append((until, water.difference(shapely.union_all([shape for year, shape in dug if year >= until]))))
    return Waters(now, ages)
