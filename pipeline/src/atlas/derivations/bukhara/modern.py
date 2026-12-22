"""Today's houses of Bukhara, with the years they were built.

OpenStreetMap has the outlines of the monuments and of about a third of the houses, and Overture Maps adds none. Where no outline is
mapped, houses are laid out by rule on lots between today's streets, as dense and as high as satellites saw the hectare
(isfahan/modern.py). They are an estimate of the city's grain, and no single one is evidence of a house in that place.
Both kinds then take their years and looks as Samarkand's do (samarkand/modern.py), but more of the old city's houses are old.
"""

from __future__ import annotations

from pathlib import Path

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import today
from atlas.derivations.city.buildings import Building
from atlas.derivations.isfahan import modern as isfahan
from atlas.derivations.samarkand import modern as samarkand
from atlas.importers.osm import Feature

# The old city was never rebuilt on a new plan: more than two in five of its houses are from before 1880, a guess, and most
# of the others came between the first and the last of these years.
REBUILT, KEPT = (1880, 1935, 2005), 0.45
# Metres between a house laid out by rule and a mapped one.
APART = 2.0


def mapped(features: list[Feature], taken: set[str], old: BaseGeometry) -> list[today.Outline]:
    """The mapped houses. A large block without a name in the old city is many houses that share walls, so it is left out."""
    shapely.prepare(old)
    return [r for r in today.outlines(features, taken) if not (r.shape.area > samarkand.BLOCK and set(r.tags) <= {"building"} and old.contains(r.middle))]


def laid_out(features: list[Feature], rows: list[today.Outline], closed: BaseGeometry, data_dir: Path) -> list[today.Outline]:
    """Houses by rule on the land between the streets that has none on the map. `closed` is ground without houses today."""
    ground = shapely.union_all([closed, isfahan.open_ground(features), *shapely.buffer([r.shape for r in rows], APART, quad_segs=1)])
    houses = isfahan.made_up(isfahan.blocks(features, ground), data_dir)
    return [today.Outline(f"rule.{i}", {"building": "yes"}, b.shape, b.shape.centroid) for i, b in enumerate(houses)]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict) -> list[Building]:
    return samarkand.buildings(rows, data_dir, geography, rebuilt=REBUILT, kept=KEPT)
