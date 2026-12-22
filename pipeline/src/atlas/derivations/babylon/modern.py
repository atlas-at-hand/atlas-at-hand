"""Today's buildings of Hillah and the villages around the ruins, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). On the ruins the programs that drew them took
walls of the excavations and of the rebuilt palace for houses, so there only what OpenStreetMap has as a house stays.
"""

from __future__ import annotations

from pathlib import Path

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.importers.osm import Feature

SOURCE_ID = "overture-babylon-2026"
# Outside Hillah every outline is kept as it is, however far from the middle.
buildings = baghdad.buildings


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines, on the ruins only those of the houses that geography.yaml names."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    site: BaseGeometry = place.area(geography["site"])
    shapely.prepare(site)
    kept = set(geography["site_houses"])
    return [r for r in rows if not site.contains(r.middle) or r.name.split(".")[0] in kept]
