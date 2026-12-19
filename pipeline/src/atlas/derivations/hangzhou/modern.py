"""Today's buildings of Hangzhou, with the years they were built, by Beijing's rules (beijing/modern.py).

OpenStreetMap has about 37,000 outlines here, so they come from Overture Maps, which adds about 188,000 that Shi and
others drew from satellite pictures. The halls of the temples and the old houses that are museums take the years of
their precincts, and in the old quarters a low house can be one of any time since the Qing. Elsewhere hand-drawn
outlines of the growing city give the year before 1980, and satellites after it.
"""

from __future__ import annotations

from pathlib import Path

from atlas.derivations.beijing import modern as beijing
from atlas.importers.osm import Feature

SOURCE_ID = "overture-hangzhou-2026"


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list:
    return beijing.outlines(data_dir, features, taken, SOURCE_ID)


buildings = beijing.buildings
