"""The Khoumane and the Rdom from OpenStreetMap.

They are strips of the widths in content/volubilis/geography.yaml, a little wider than the streams are so that they read as
water. Nobody has mapped older beds, so the same ones run in every age. Only today's ponds came late.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.fez.river import today
from atlas.importers.osm import Feature


def waters(features: list[Feature], inland: list[shapely.Polygon], river: dict) -> tuple[BaseGeometry, Waters]:
    """The running water, and all water of each age."""
    running, _, whole = today(features, inland, river)
    return running, Waters(running.union(whole), [(place.year(river["ponds_from"]) - 1, running)])
