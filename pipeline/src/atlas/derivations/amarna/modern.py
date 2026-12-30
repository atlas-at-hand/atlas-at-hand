"""Today's buildings of Mallawi, Deir Mawas, the four villages on the plain of Amarna and those in the valley, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). In the desert and among the ruins the programs
that drew them took walls and rocks for houses, so there only what OpenStreetMap has as a house stays.
"""

from __future__ import annotations

from pathlib import Path

import shapely

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.importers.osm import Feature

SOURCE_ID = "overture-amarna-2026"
buildings = baghdad.buildings


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines, among the ruins only those of the houses that geography.yaml names."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    site = shapely.union_all([place.area(area) for area in geography["site"]])
    shapely.prepare(site)
    kept = set(geography["site_houses"])
    return [r for r in rows if not site.contains(r.middle) or r.name.split(".")[0] in kept]
