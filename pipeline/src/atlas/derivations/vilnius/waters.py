"""The Neris and the Vilnia through time.

Today's rivers and ponds are OpenStreetMap's, and they hold for every age: the Neris has kept its course through the
valley since the town began, and the old arms and the Vingria brook that once ran through the town are not drawn. Ponds
dug or dammed later would be listed with their years under `dug` in content/vilnius/geography.yaml.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters, without_specks
from atlas.derivations.moscow import waters as moscow
from atlas.importers.osm import Feature


def waters(geography: dict, features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, Waters]:
    """The river of today, and the water of every age of the geography."""
    river, whole = moscow.today(features, inland)
    found = moscow.waters(geography, whole, moscow.dug(geography, features))
    ages = [(until, shape if until == place.NOW else without_specks(shape.buffer(4).buffer(-8).buffer(4))) for until, shape in found.ages]
    return river, Waters(found.today, ages)
