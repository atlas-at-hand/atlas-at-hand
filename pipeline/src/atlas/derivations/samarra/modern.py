"""Today's buildings of Samarra and the villages along the Tigris, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). On the ruins the programs that drew them took walls of the
excavations and of palaces for houses, so inside `site` only what OpenStreetMap has as a building stays.
"""

from __future__ import annotations

from pathlib import Path

import shapely

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.importers.osm import Feature

SOURCE_ID = "overture-samarra-2026"
buildings = baghdad.buildings


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines, on the ruins only those that OpenStreetMap has too and that are no ruin."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    ruins = {f.id for f in features if f.tags.get("historic") or f.tags.get("building") in ("ruins", "collapsed")}
    mapped = {f.id for f in features} - ruins
    site = shapely.union_all([place.area(points) for points in geography["site"]])
    shapely.prepare(site)
    return [r for r in rows if r.name.split(".")[0] not in ruins and (not site.contains(r.middle) or r.name.split(".")[0] in mapped)]
