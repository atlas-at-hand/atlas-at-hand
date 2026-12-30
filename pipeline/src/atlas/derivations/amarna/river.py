"""The Nile at Amarna in the bed of each age, its western arm the Bahr Yussef, the Ibrahimiya canal and the lakes of Maru-Aten.

Where the river ran in Akhenaten's time is uncertain. The beds are lines drawn by hand in content/amarna/geography.yaml, and
Thebes' module makes water of them. OpenStreetMap has the arm and the canal as lines only, so their widths are estimates.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.river import on_land
from atlas.derivations.baghdad import river as baghdad
from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.thebes import river as thebes
from atlas.importers.osm import Feature

__all__ = ["arm", "on_land", "today", "waters"]

# The lines on OpenStreetMap, and how wide the water is in satellite pictures, in metres.
ARM, CANAL = {"w58008019": 46}, {"w29702922": 48, "w1079887758": 48}


def _strip(features: list[Feature], widths: dict[str, float]) -> BaseGeometry:
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    found = [place.plane(f.shape).buffer(widths[f.id] / 2) for f in features if f.id in widths]
    if len(found) < len(widths):
        raise ValueError(f"a line of water is missing: {sorted(widths)}")
    return shapely.union_all(found).intersection(window)


def arm(features: list[Feature]) -> BaseGeometry:
    """The Bahr Yussef, an old arm of the Nile that is there in every age."""
    return _strip(features, ARM)


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The Nile, and all water of today with the arm and the canal."""
    nile, whole = baghdad.today(features, inland)
    return nile, shapely.union_all([whole, arm(features), _strip(features, CANAL)])


def waters(geography: dict, nile: BaseGeometry, whole: BaseGeometry, branch: BaseGeometry) -> Waters:
    found = thebes.waters(geography, nile, whole)
    return Waters(found.today, [(until, shapely.union_all([shape, branch])) for until, shape in found.ages])
