"""The Ganges at Varanasi: today's river, the lakes that lay behind the city until the 1820s, and the bank of sand across from it.

The river has kept to its high west bank, of clay and lime, for as long as the city has stood, so its line is today's in
every age. The lakes are drawn by hand in content/varanasi/geography.yaml around the parks that lie in their beds.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller water of today is wells and pools, which the map would draw as specks. The stepped tanks are landmarks.
SMALLEST = 3500
# Points in the Ganges: off Assi, off Dashashwamedh, under Malviya Bridge, and below the fort of Ramnagar.
GANGES = ((25.28600, 83.01200), (25.30600, 83.01500), (25.32200, 83.03400), (25.26800, 83.02300))


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The river, and all water of today that is large enough to read as water."""
    rivers = []
    for f in features:
        # The Ganges itself is tagged `water=ganga_river`.
        flowing = f.tags.get("water", "").endswith("river") or f.tags.get("waterway") == "riverbank"
        if flowing and f.shape.geom_type.endswith("Polygon"):
            rivers.append(shapely.make_valid(place.plane(f.shape)))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    joined = shapely.union_all(rivers).intersection(window).buffer(3).buffer(-3)
    seeds = [shapely.Point(place.spot(p)) for p in GANGES]
    river = shapely.union_all([p for p in place.polygons(joined) if any(p.buffer(20).contains(s) for s in seeds)])
    if not all(river.buffer(60).contains(s) for s in seeds):
        raise ValueError("the Ganges of OpenStreetMap has a gap or another course")
    return river, shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)])


def waters(geography: dict, whole: BaseGeometry) -> Waters:
    """Today's water, and all water until each of the years in which lakes were drained."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lakes = [(place.year(lake["until"]), rough(place.area(lake["area"]).buffer(-25).buffer(25), 9, 130)) for lake in geography["lakes"]]
    return Waters(whole, [(year, shapely.union_all([whole, *(shape for until, shape in lakes if until >= year)]).intersection(window))
                          for year in sorted({until for until, _ in lakes})])


def sandbank(geography: dict, river: BaseGeometry) -> BaseGeometry:
    """The bare sand on the inside of the river's bend, which every flood covers."""
    return shapely.union_all([rough(place.area(points), 45, 420) for points in geography["sand"]]).difference(river.buffer(-3))
