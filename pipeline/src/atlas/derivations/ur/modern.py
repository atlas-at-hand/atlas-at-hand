"""Today's buildings of Nasiriyah, the air base and the villages, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). On the ruins OpenStreetMap's mappers drew walls and
even the steps of the ziggurat as buildings, so there none is kept.
"""

from __future__ import annotations

from pathlib import Path

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.importers.osm import Feature

SOURCE_ID = "overture-ur-2026"
buildings = baghdad.buildings


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines, on the ruins only those of the houses that geography.yaml names."""
    site: BaseGeometry = place.area(geography["site"])
    shapely.prepare(site)
    kept = set(geography["site_houses"])
    return [r for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID) if not site.contains(r.middle) or r.name.split(".")[0] in kept]
