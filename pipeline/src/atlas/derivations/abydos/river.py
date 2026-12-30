"""The Nile at Abydos, the canal that led from it to the temples, and the canals of today.

Where the Nile ran in antiquity is not known here, so its bed of today is drawn at all dates. Strabo tells of a canal from the river to Abydos. Its line in
content/abydos/geography.yaml is a guess. OpenStreetMap has today's canals as lines only, so their widths are estimates from satellite pictures.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.babylon.river import on_land
from atlas.derivations.baghdad import river as baghdad
from atlas.derivations.city import place
from atlas.derivations.thebes.river import waters
from atlas.importers.osm import Feature

__all__ = ["on_land", "today", "waters"]

# The canals on OpenStreetMap that are wide enough to show, in metres: two along the river, and the one that runs past Abydos.
CANALS = {"w117082985": 42, "w134594127": 30, "w126942099": 22}


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The Nile, and all water of today with the canals."""
    nile, whole = baghdad.today(features, inland)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lines = {f.id: place.plane(f.shape) for f in features if f.id in CANALS and f.shape.geom_type == "LineString"}
    if missing := CANALS.keys() - lines.keys():
        raise ValueError(f"a canal is missing: {sorted(missing)}")
    return nile, shapely.union_all([whole, *(line.buffer(CANALS[name] / 2) for name, line in lines.items())]).intersection(window)
