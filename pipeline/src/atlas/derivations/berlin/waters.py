"""The Spree, the Havel and the canals through time.

In the historic middle the water of each map from 1650 to 1940 comes from the State of Berlin's maps: the moats of the
town wall and the fortress, the arms of the Spree and the Luisenstädtischer Kanal of 1852 to 1926. From 1850 today's
river and canals are added to them. Outside them the water is today's, without the canals and harbours before the
years they were dug.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.berlin.maps import YEARS, Maps
from atlas.derivations.city import place, shores
from atlas.importers.osm import Feature

# The water of each map stands until the year before the next one's, and today's after the last.
# From the map of this year on, today's river in the middle is the river of the time.
BANKS = 1850
UNTIL = {1650: 1660, 1690: 1735, 1750: 1775, 1800: 1825, 1850: 1865, 1880: 1895, 1910: 1925, 1940: 1960}


def _is_water(feature: Feature) -> bool:
    return feature.tags.get("natural") == "water" and feature.shape.geom_type.endswith("Polygon") and feature.tags.get("water") not in ("pool", "fountain", "wastewater", "basin")


def rivers(features: list[Feature]) -> BaseGeometry:
    """Today's rivers, canals and harbours that are wide enough to read as water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    parts = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features if _is_water(f) and f.tags.get("water") in ("river", "canal", "harbour", "lock")]
    return shapely.union_all([p for p in parts if p.area > 2_000]).buffer(3).buffer(-3)


def dug(features: list[Feature], geography: dict, river: BaseGeometry) -> list[tuple[int, BaseGeometry]]:
    """Today's water of each canal and harbour, with the year it was dug."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    canals = {c["name"]: place.year(c["dug"]) for c in geography["canals"]}
    harbours = {h["name"]: place.year(h["dug"]) for h in geography["harbours"]}
    lines: dict[str, list] = {}
    out = []
    for f in features:
        name = f.tags.get("name")
        if f.tags.get("waterway") == "canal" and f.shape.geom_type == "LineString" and name in canals:
            lines.setdefault(name, []).append(place.plane(f.shape))
        elif _is_water(f) and name in harbours:
            out.append((harbours[name], shapely.make_valid(place.plane(f.shape)).intersection(window).buffer(4)))
    for name, found in lines.items():
        out.append((canals[name], river.intersection(shapely.union_all(found).buffer(45, cap_style="flat"))))
    return out


def waters(maps: Maps, river: BaseGeometry, inland: list[BaseGeometry], canals: list[tuple[int, BaseGeometry]]) -> shores.Waters:
    """The whole water until each of some years. Inside the maps' window the map's water stands in."""
    today = shapely.union_all([river, *inland])
    window = maps.window
    outside = today.difference(window)
    ages = []
    for year in YEARS:
        until = UNTIL[year]
        later = shapely.union_all([shape for made, shape in canals if made > until])
        dug_by = [shape for made, shape in canals if made <= until]
        # The early maps colour only the town and the land around it, and today's water stands for the rest. The
        # canals are too narrow on the maps to be read everywhere, so today's canals of the time are added.
        mapped = shapely.union_all([maps.water[year], today.intersection(window).difference(maps.drawn[year]), *dug_by]).intersection(window)
        if year >= BANKS:
            # The river's banks in the middle have kept their places since the quays of the 19th century, and the maps
            # lose much of the water under bridges and labels.
            mapped = shapely.union_all([mapped, today.intersection(window).difference(later)])
        ages.append((until, shapely.union_all([mapped, outside.difference(later)])))
    ages.append((place.NOW, today))
    return shores.Waters(today, [(until, shores.without_specks(shape.buffer(4).buffer(-8).buffer(4))) for until, shape in ages])
