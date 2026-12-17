"""Today's buildings of Damascus, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from
satellite pictures, with the pieces of one house joined (baghdad/modern.py). Hardly any has a year or a height. In the
old city and the quarters of before 1960, hand-drawn outlines give the year, and elsewhere satellites (city/built.py).
Heights are the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-damascus-2026"
# In the old city most houses of today came after the first of these years and before the last.
REBUILT = (1860, 1930, 2005)
# One old house in so many is older than 1860.
KEPT = 0.25
# Higher than this only with steel and lifts.
TOWER = 40
# In the old town the programs and the joining make one outline of a whole block of houses that share walls. Larger ones
# without a name are left out there, so the old houses laid out by rule stay.
BLOCK = 1200


def outlines(data_dir: Path, features: list[Feature], taken: set[str], old: BaseGeometry) -> list[today.Outline]:
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    shapely.prepare(old)
    return [r for r in rows if not (r.shape.area > BLOCK and set(r.tags) <= {"building"} and old.contains(r.middle))]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1946) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    poor = prep(shapely.union_all([place.area(points) for points in geography["crowded"]]))
    fires = [(prep(place.area(t["area"])), t["burned"]) for t in geography["towns"] if "burned" in t]
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(1700, 1860))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for larger ones.
            if year < 1960 and own.random() < 0.35:
                year = max(drawn, int(own.integers(1962, 2012)))
        for burned, fire in fires:
            if burned.contains(row.middle) and year <= fire:
                year = int(own.integers(fire + 1, fire + 40))
        kind, height = looks(row, year, usual, crowded=poor.contains(row.middle), old=in_old, rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, *, crowded: bool, old: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and walls too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.8, 1.4) / 3.2), 1, 14)) * 3.2 + 0.8
    if area < 90:
        height = min(height, 7.2)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 20)
    if use in HALLS or (area > 2500 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 13))
    if levels and levels < 60:
        height = levels * 3.2 + 0.8
    if tagged and 2 < tagged < 300:
        height = tagged
    if old and year < 1925:
        # Courtyard houses with an upper storey of timber and mud brick over the lane.
        return ("bayed" if rng.random() < 0.7 else "mudbrick"), min(height, 9.6)
    if year < 1920:
        return "mudbrick", min(height, 7.2)
    if height > TOWER and year > 1975:
        return ("glass" if rng.random() < 0.3 else "slab"), height
    if crowded and year > 1960:
        # Blocks of bare concrete and cinder block on small plots, built by their owners.
        return "dusty", min(height, 13.6)
    if year < 1960:
        # The French years and after: houses and flats of dressed stone with balconies.
        return ("khedival" if rng.random() < 0.6 else "villa"), height
    if use in HOUSES and height < 9:
        return "villa", height
    # Blocks of flats of four to eight storeys faced with pale stone, with deep balconies.
    return ("polykatoikia" if rng.random() < 0.6 else "dusty"), height
