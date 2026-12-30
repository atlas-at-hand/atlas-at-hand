"""Today's buildings in the Supe valley and on the irrigated plain, with the years they were built, made as Chan Chan's are
(chan_chan/modern.py): outlines from Overture Maps, years from satellites, and heights from the mean of each hectare.

The programs that find houses in pictures take walls of ruins for houses. So inside the sites, which content/caral/geography.yaml
outlines as `ruins`, only what OpenStreetMap knows as a building stays, and none of its pyramids.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from atlas.derivations.chan_chan import modern as chan_chan
from atlas.derivations.city import today
from atlas.derivations.city.buildings import Building
from atlas.derivations.lima import modern as lima
from atlas.importers.osm import Feature

SOURCE_ID = "overture-caral-2026"
# Half of the valley's houses cover less than 45 square metres, so smaller ones stay than in a large city: metres from the middle,
# tolerance, and the smallest area.
DETAIL = ((4_000, 0.8, 20), (8_000, 1.5, 30), (99_000, 2.0, 45))


def outlines(data_dir: Path, features: list[Feature], taken: set[str], ruins: list[list]) -> list[today.Outline]:
    pyramids = {f.id for f in features if f.tags.get("building") == "pyramid" or ("historic" in f.tags and "building" in f.tags)}
    return chan_chan.outlines(data_dir, features, taken | pyramids, ruins, SOURCE_ID, DETAIL)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, waters) -> list[Building]:
    made = lima.buildings(rows, data_dir, geography, waters, seed=1994)
    return [replace(b, height=min(b.height, highest(b.shape.area))) for b in made]


def highest(area: float) -> float:
    """The most a house of so many square metres rises. A mean over a hectare of a village says little about its sheds and small houses,
    most of which have one floor."""
    return 3.5 if area < 70 else 6.4 if area < 160 else 99
