"""Today's buildings of Nasiriyah, the air base and the villages, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). On the ruins OpenStreetMap's mappers drew walls and
even the steps of the ziggurat as buildings, so there none is kept.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building
from atlas.importers.osm import Feature

SOURCE_ID = "overture-ur-2026"
# Nasiriyah was founded in this year. In its old town Baghdad's rule gives the houses that were never rebuilt years from 1780 to 1900.
FOUNDED = 1872
OLDEST = (1780, 1900)
# No house of the first town covered as many square metres as this. Those that do are later.
LARGE = 420


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict) -> list[Building]:
    return [founded(b) for b in baghdad.buildings(rows, data_dir, geography)]


def founded(house: Building) -> Building:
    """A house of the old town with a year after its founding."""
    if house.start >= OLDEST[1]:
        return house
    if house.shape.area > LARGE:
        return replace(house, kind="hall", start=1960 + house.seed % 45)
    share = max(0, house.start - OLDEST[0]) / (OLDEST[1] - OLDEST[0])
    return replace(house, start=FOUNDED + int(share * (1915 - FOUNDED)))


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines, on the ruins only those of the houses that geography.yaml names."""
    site: BaseGeometry = place.area(geography["site"])
    shapely.prepare(site)
    kept = set(geography["site_houses"])
    return [r for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID) if not site.contains(r.middle) or r.name.split(".")[0] in kept]
