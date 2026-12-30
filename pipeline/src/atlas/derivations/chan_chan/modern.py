"""Today's buildings of Trujillo and the towns around it, with the years they were built, made as Lima's are
(lima/modern.py): outlines from Overture Maps, years from hand-drawn outlines of the older city and from satellites, and
heights from the mean of each hectare.

The programs that find houses in pictures take many ruined walls for houses. So inside the ruins, which
content/chan_chan/geography.yaml outlines, only what OpenStreetMap knows as a building stays.
"""

from __future__ import annotations

from pathlib import Path

import shapely
from shapely.prepared import prep

from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.lima import modern as lima
from atlas.importers.osm import Feature

SOURCE_ID = "overture-chan-chan-2026"
# From how many square metres a building among the ruins is a mound and not a house.
MOUND = 1500


def outlines(data_dir: Path, features: list[Feature], taken: set[str], ruins: list[list], source: str = SOURCE_ID, detail: tuple = lima.DETAIL) -> list[today.Outline]:
    """Every building of today but the landmarks', on the city's plane, without the walls of the ruins and without the great
    mounds there, which OpenStreetMap has as buildings too. Another city gives its own `source` and `detail`."""
    rows = lima.outlines(data_dir, features, taken, source, detail)
    known = {f.id for f in features if "building" in f.tags}
    inside = prep(shapely.union_all([place.area(points) for points in ruins]))
    return [row for row in rows if not inside.contains(row.middle) or (_osm(row.name) in known and row.shape.area < MOUND)]


def _osm(name: str) -> str:
    """The id in OpenStreetMap that a name begins with, if it has one."""
    return name.split(".")[0]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, waters) -> list[Building]:
    return lima.buildings(rows, data_dir, geography, waters, seed=1619)
