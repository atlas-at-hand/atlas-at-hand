"""The Yamuna at Agra: today's river, and the fuller river before the Agra Canal and the barrages took its water.

content/agra/geography.yaml says how much wider it was and which banks of today were water. The river never ran
over the fort, the Taj Mahal or the walled gardens, which stood on its banks.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller water of today is ponds and pools, which the map would draw as specks.
SMALLEST = 6000
# Points in the Yamuna: below the fort, by Itimad-ud-Daulah, behind the Taj Mahal and downstream. OpenStreetMap calls
# drains rivers too, and only what touches these is the Yamuna.
YAMUNA = ((27.18200, 78.02700), (27.19800, 78.03050), (27.17700, 78.04600), (27.20500, 78.07500))
# The river of today from when the barrages upstream were built.
TODAY = 1960


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The river, and all water of today that is large enough to read as water."""
    rivers = []
    for f in features:
        flowing = f.tags.get("water") == "river" or f.tags.get("waterway") == "riverbank"
        if flowing and f.shape.geom_type.endswith("Polygon"):
            rivers.append(shapely.make_valid(place.plane(f.shape)))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    joined = shapely.union_all(rivers).intersection(window).buffer(3).buffer(-3)
    seeds = [shapely.Point(place.spot(p)) for p in YAMUNA]
    river = shapely.union_all([p for p in place.polygons(joined) if any(p.buffer(20).contains(s) for s in seeds)])
    return river, shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)])


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry, banks: BaseGeometry) -> Waters:
    """Today's water, and the river before the canal. `banks` is the land that stood by the water then."""
    entry = geography["river"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    fuller = shapely.union_all([rough(river.buffer(entry["wider"]), 10, 160), *(place.area(b["area"]) for b in entry["banks"])])
    old = fuller.difference(banks.buffer(4)).intersection(window)
    return Waters(whole, [(place.year(entry["until"]), old), (TODAY, river.intersection(window))])
