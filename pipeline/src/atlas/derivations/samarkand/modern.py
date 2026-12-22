"""Today's buildings of Samarkand, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from
satellite pictures, with the pieces of one house joined (baghdad/modern.py). Hardly any has a year or a height. In the
old city, the Russian town and the quarters of before 1960, hand-drawn outlines give the year, and elsewhere
satellites (city/built.py). Heights are the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-samarkand-2026"
# In the old city most houses of today came after the first of these years and before the last, and one in so many is older.
REBUILT = (1880, 1950, 2010)
KEPT = 0.2
# Higher than this only with steel and lifts.
TOWER = 40
# In the old city the programs and the joining make one outline of a block of houses that share walls. Larger ones
# without a name are left out there, so the old houses laid out by rule stay.
BLOCK = 1200
# Houses smaller than this, in square metres, with no more than two floors, get a roof that slopes from all sides.
HIPPED = 400
# The Russian town and the old city had houses of one or two floors. Without a year of their own, buildings of more
# floors than this came after the first year, and those larger than so many square metres after the second.
HIGH, LARGE = (4, 1960), (1200, 1930)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], old: BaseGeometry) -> list[today.Outline]:
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    shapely.prepare(old)
    return [r for r in rows if not (r.shape.area > BLOCK and set(r.tags) <= {"building"} and old.contains(r.middle))]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1925, *, rebuilt: tuple[int, int, int] = REBUILT, kept: float = KEPT) -> list[Building]:
    """`rebuilt` and `kept` say when the old city's houses of today were built, as REBUILT and KEPT do for Samarkand."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    old = prep(place.area(geography["later"][0]["areas"][0]))
    russian = prep(place.area(geography["later"][0]["areas"][1]))
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*rebuilt)) if own.random() > kept else int(own.integers(1800, 1880))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for larger ones.
            if year < 1960 and own.random() < 0.35:
                year = max(drawn, int(own.integers(1962, 2015)))
        if not known:
            year = max(year, _not_before(row, own))
        kind, height = looks(row, year, usual, old=in_old, russian=russian.contains(row.middle), rng=own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind in ("pastel", "khedival") and row.shape.area < HIPPED and height < 8:
            building = roofed(building, 0.32)
        out.append(building)
    return out


def _not_before(row: today.Outline, rng: np.random.Generator) -> int:
    """The first year in which a building this high or this large can have stood, given the city's houses before then."""
    levels = number(row.tags.get("building:levels")) or 0
    if levels >= HIGH[0]:
        return int(rng.integers(HIGH[1], 1992))
    if row.shape.area > LARGE[0]:
        return int(rng.integers(LARGE[1], 1975))
    return 0


def looks(row: today.Outline, year: int, usual: float, *, old: bool, russian: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and walls too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 6) * rng.uniform(0.8, 1.4) / 3.1), 1, 16)) * 3.1 + 0.8
    if area < 90:
        height = min(height, 6.8)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 20)
    if use in HALLS or (area > 2500 and use in ("yes", "university", "school", "hospital", "industrial")):
        return "hall", min(height, rng.uniform(7, 13))
    if levels and levels < 60:
        height = levels * 3.1 + 0.8
    if tagged and 2 < tagged < 300:
        height = tagged
    if old and year < 1930:
        # Houses of mud brick on a frame of timber around a yard, flat roofed, of one or two floors.
        return ("mudbrick" if rng.random() < 0.7 else "baghdadi"), min(height, 7.5)
    if russian and year < 1925:
        # The Russian town: houses of brick, plastered or bare, under iron roofs.
        return ("pastel" if rng.random() < 0.6 else "khedival"), min(height, 9.5)
    if year < 1930:
        return "mudbrick", min(height, 6.8)
    if height > TOWER and year > 1990:
        return ("glass" if rng.random() < 0.35 else "slab"), height
    if area > 300 and height > 9:
        # Flats: of brick and plaster with high ceilings until the 1950s, of concrete panels from about 1960.
        if year < 1958:
            return "stalinka", height
        if year < 1992:
            return "panel", height
        return ("flats" if rng.random() < 0.5 else "dusty"), height
    if use in HOUSES or height < 9:
        # Houses of one or two floors around a yard, of brick or plastered blocks, many under roofs of iron sheets.
        return ("pastel" if rng.random() < 0.55 else "baghdadi"), min(height, 8.5)
    return ("dusty" if rng.random() < 0.6 else "flats"), height
