"""Today's buildings of al-Khidhr, of the farms along the Euphrates and by the Main Outfall Drain, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). On the ruins of Uruk itself none is kept: what stands
there today is drawn as landmarks, and the rest are walls that mappers and programs took for buildings.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.ur import modern as ur
from atlas.importers.osm import Feature

SOURCE_ID = "overture-uruk-2026"
# Al-Khidhr was a village before it became a subdistrict in 1921. In its old part Baghdad's rule gives the houses that were never
# rebuilt years from 1780 to 1900. They get later ones here, since few houses of mud last longer.
OLDEST, FIRST, LAST = (1780, 1900), 1890, 1935


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict) -> list[Building]:
    return [settled(b) for b in baghdad.buildings(rows, data_dir, geography)]


def settled(house: Building) -> Building:
    """A house of the old village with a year that a house of mud or brick can have."""
    if house.start >= OLDEST[1]:
        return house
    if house.shape.area > ur.LARGE:
        return replace(house, kind="hall", start=1960 + house.seed % 45)
    share = max(0, house.start - OLDEST[0]) / (OLDEST[1] - OLDEST[0])
    return replace(house, start=FIRST + int(share * (LAST - FIRST)))


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines, without those on the ruins."""
    site = place.area(geography["site"])
    return [r for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID) if not site.contains(r.middle)]
