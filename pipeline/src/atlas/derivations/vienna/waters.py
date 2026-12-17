"""The Danube, its arms and the Wien river through time.

Before the regulation of 1870 to 1875 the Danube ran in many arms between gravel banks and meadow woods. The cadastre
of 1829 drew them, and its water stands for every year before 1875, though the arms moved from flood to flood. The new
straight bed opened in 1875, the Wien river got its walls from 1895, and the New Danube was dug from 1972 to 1988.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.derivations.vienna.ogd import Ogd
from atlas.importers.osm import Feature

# Water in the cadastre of 1829. Gravel banks and meadows lay dry at low water.
WET = {"Fluss", "Kanal", "Teich", "Bach"}
# The pictures of the water until each of these years.
REGULATED, WALLED, NEW_DANUBE = 1875, 1899, 1975
# Dug from 1972 to 1988, beside the island that its earth built.
NEW = "Neue Donau"


def _is_water(feature: Feature) -> bool:
    return feature.tags.get("natural") == "water" and feature.shape.geom_type.endswith("Polygon")


def _named(features: list[Feature], names: set[str]) -> BaseGeometry:
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return shapely.union_all([shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features if _is_water(f) and f.tags.get("name") in names])


def rivers(features: list[Feature]) -> BaseGeometry:
    """Today's Danube, the New Danube and the Danube canal."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    parts = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features if _is_water(f) and f.tags.get("water") in ("river", "canal")]
    return shapely.union_all([p for p in parts if p.area > 15_000]).buffer(4).buffer(-4)


def old(data: Ogd) -> BaseGeometry:
    """The water of 1829 where the cadastre covers the city, without streams too narrow to read as water. It takes a
    minute, so it is kept."""

    def make() -> BaseGeometry:
        cadastre = [f.shape for f in data.read("FRANZKATOGD") if f.tags.get("TYP") in WET]
        traced = [f.shape for f in data.read("HISTGEWAESSEROGD") if f.tags.get("HIST") == "1829"]
        whole = shapely.union_all([*cadastre, *traced]).buffer(1).buffer(-1)
        return shores.without_specks(whole.buffer(-7).buffer(8))

    return data.made("water-1829", make)


def covered(features: list[Feature]) -> BaseGeometry:
    """The ground of the City of Vienna, which its data and the cadastre of 1829 cover."""
    return next(shapely.make_valid(place.plane(f.shape)) for f in features
                if f.tags.get("boundary") == "administrative" and f.tags.get("admin_level") == "4" and f.tags.get("name") == "Wien" and f.shape.geom_type.endswith("Polygon"))


def waters(features: list[Feature], data: Ogd, river: BaseGeometry, inland: list[BaseGeometry]) -> shores.Waters:
    today = shapely.union_all(inland)
    wien = _named(features, {"Wienfluss"})
    dug = _named(features, {NEW})
    then = old(data)
    # Outside the city the cadastre has no water, and today's river stands for the old one.
    outside = river.difference(covered(features)).difference(dug)
    # The arms that the regulation cut off, which are lakes now.
    arms = shapely.union_all([shapely.make_valid(place.plane(f.shape)) for f in features if _is_water(f) and f.tags.get("water") == "oxbow"])
    wild_wien = then.intersection(wien.buffer(80))
    ages = [
        (REGULATED, shapely.union_all([then, outside])),
        (WALLED, shapely.union_all([river.difference(dug), arms, wild_wien])),
        (NEW_DANUBE, today.difference(dug)),
    ]
    return shores.Waters(today, [(until, shores.without_specks(shape.buffer(6).buffer(-12).buffer(6))) for until, shape in ages])
