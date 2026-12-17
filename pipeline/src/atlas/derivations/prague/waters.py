"""The Vltava and its arms through time.

Today's river, harbours and ponds are OpenStreetMap's. Before the embankments of the 19th and early 20th centuries the
river was wider along its banks, side arms parted islands from the shore at Karlín, Holešovice and Libeň, and mill races
ran beside it. These are drawn by hand in content/prague/geography.yaml, with the harbours and reservoirs that were dug
later. Their lines follow old maps only roughly.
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
    return river, Waters(found.today, [(until, without_specks(shape.buffer(4).buffer(-8).buffer(4))) for until, shape in found.ages])


def banks(geography: dict) -> list[BaseGeometry]:
    """The land beside the river that was water before its embankment, where no house stood."""
    return [moscow.course(points) for points in geography["rivers"]["channels"].values()]
