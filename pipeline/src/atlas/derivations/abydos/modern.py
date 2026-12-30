"""Today's buildings of Arabah el-Madfuna, the other villages along the desert, Bardis and el-Balyana, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). Among the ruins the programs that drew them took walls
and heaps for houses, so there only what geography.yaml names as a house stays.
"""

from __future__ import annotations

from pathlib import Path

import shapely

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.importers.osm import Feature

SOURCE_ID = "overture-abydos-2026"
buildings = baghdad.buildings


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines without what lies among the ruins."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    site = shapely.union_all([place.area(area) for area in geography["site"]])
    shapely.prepare(site)
    return [r for r in rows if not site.contains(r.middle)]
