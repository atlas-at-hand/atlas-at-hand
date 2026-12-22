"""Today's buildings of Argos, Nafplio and the villages of the plain, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures,
with the pieces of one house joined (baghdad/modern.py). Hardly any has a year. In the old town of Nafplio most are from the
19th century, in the towns hand-drawn outlines say when the ground was reached, and elsewhere satellites do (city/built.py).
Heights come from the floors that the map knows, and are an estimate everywhere else.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, SMALL, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-mycenae-2026"
PITCH = 0.4
# The middles of Argos and Nafplio, around which blocks of flats stand, and how far they reach.
MIDDLES, REACH = ((-2790, -1720), (3950, -9250)), 1500
# Away from the towns outlines lose the corners that do not show, and sheds are left out: from how far, tolerance, smallest area.
PLAIN, SHED = 1.5, 60


def sites(geography: dict) -> BaseGeometry:
    """The fenced sites, where the outlines that programs drew are walls and shelters."""
    return shapely.union_all([place.area(a) for a in geography["sites"]])


def outlines(data_dir: Path, features: list[Feature], taken: set[str], shut: BaseGeometry) -> list[today.Outline]:
    rows = [r for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID) if not shut.contains(r.middle)]
    out = []
    for r in rows:
        if nearness(r.middle) > 0 or r.tags["building"] in CHURCHES:
            out.append(r)
        elif (shape := clean(r.shape, PLAIN)) is not None and shape.area >= SHED:
            out.append(today.Outline(r.name, r.tags, shape, r.middle))
    return out


def nearness(at: shapely.Point) -> float:
    """1 in the middle of Argos or Nafplio, 0 from REACH metres away on."""
    return max(max(1 - np.hypot(at.x - x, at.y - y) / REACH for x, y in MIDDLES), 0.0)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1829) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=15)
    nafplio, argos = (prep(place.area(geography[name])) for name in ("old_nafplio", "old_argos"))
    fills = [(place.year(f["until"]), prep(place.area(f["area"]))) for f in geography["fills"]]
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own, area = dice(row.name), row.shape.area
        known, reached = started(row.tags, own), later.year(row.middle)
        old = nafplio.contains(row.middle)
        if known:
            year = known
        elif old and own.random() < 0.8:
            year = int(own.integers(1825, 1915))
        elif reached is not None and row.tags["building"] not in CHURCHES and own.random() < (0.16 if argos.contains(row.middle) else 0.2) and area < 300:
            year = max(reached, 1830) + int(own.integers(0, 40))
        elif reached is not None:
            year = max(int(own.triangular(1950, 1972, 2004)), reached)
        else:
            year = drawn
        won = max((until for until, shape in fills if shape.contains(row.middle)), default=0)
        year = max(year, won + 3)
        out.append(looks(row, year, nearness(row.middle), old, own))
    return out


def looks(row: today.Outline, year: int, near: float, old: bool, rng: np.random.Generator) -> Building:
    use, area, seed = row.tags["building"], row.shape.area, int(rng.integers(1, 32000))
    levels = number(row.tags.get("building:levels")) or 0
    if levels > 12:
        levels = 0
    if use in CHURCHES:
        return roofed(Building(row.shape, "church", min(4.5 + area**0.5 * 0.35, 14), year, place.NOW, seed=seed), PITCH)
    if use in SMALL or area < 34:
        return Building(row.shape, "farm", rng.uniform(2.4, 3.2), year, place.NOW, seed=seed, paved=False)
    if use in HALLS or (area > 520 and use not in ("apartments", "residential", "hotel") and near < 0.55):
        return roofed(Building(row.shape, "farm" if near == 0 else "hall", levels * 3.2 + 0.9 if levels else rng.uniform(4.5, 8), year, place.NOW, seed=seed, paved=near > 0), 0.2)
    if year < 1935:
        floors = levels or (rng.choice([2, 2, 3]) if old else rng.choice([1, 1, 2]))
        return roofed(Building(row.shape, "neoclassical" if near > 0 else "house", floors * 3.7 + 0.8, year, place.NOW, seed=seed), PITCH)
    if near > 0 and not old and rng.random() < 0.25 + near:
        return Building(row.shape, "polykatoikia", 3.2 * (levels or max(2, round(1.6 + 3 * near + rng.normal(0, 0.8)))) + 0.9, year, place.NOW, seed=seed)
    height = 3.2 * (levels or (1 if rng.random() < 0.5 else 2)) + 0.6
    own = Building(row.shape, "plastered" if rng.random() < 0.5 else "villa", height, year, place.NOW, seed=seed, paved=near > 0)
    return roofed(own, PITCH) if rng.random() < 0.75 else own
