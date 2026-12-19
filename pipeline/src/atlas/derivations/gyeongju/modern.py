"""Today's buildings of Gyeongju, with the years they were built, by Seoul's rules (seoul/modern.py).

OpenStreetMap has fewer than 7,000 outlines here, so they come from Overture Maps, which adds about 24,000 that Shi and
others drew from satellite pictures. The halls of the temples, the school and the guest house take the years of their
precincts, and low houses in the quarters of hanok around the tombs and at Gyochon are hanok. Elsewhere hand-drawn
outlines of the growing town give the year before 1980, and satellites after it.
"""

from __future__ import annotations

from pathlib import Path

from atlas.derivations.seoul import modern as seoul
from atlas.importers.osm import Feature

SOURCE_ID = "overture-gyeongju-2026"


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list:
    return seoul.outlines(data_dir, features, taken, SOURCE_ID)


buildings = seoul.buildings
