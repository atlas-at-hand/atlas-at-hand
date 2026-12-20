"""Today's buildings of Jerusalem, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from
satellite pictures, with the pieces of one house joined (baghdad/modern.py). Few have a year. In the Old City and the
quarters of before 1967, hand-drawn outlines give the year, and elsewhere satellites (city/built.py). Heights are the
tagged ones, or else the mean of the houses in each hectare, seen from space. A law of 1918, kept by every government
since, has new buildings faced with the pale limestone of the hills, so nearly all look alike in colour.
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

SOURCE_ID = "overture-jerusalem-2026"
# In the Old City most houses of today were built or rebuilt between the first of these years and the last.
REBUILT = (1250, 1700, 1960)
# One old house in so many is older than the Mamluks.
KEPT = 0.2
# The Jewish Quarter was rebuilt between these years after 1967.
RESTORED = (1969, 1990)
# Higher than this only with steel and lifts.
TOWER = 40
# In the Old City the programs and the joining make one outline of a whole block of houses that share walls. Larger
# ones without a name are left out there, so the old houses laid out by rule stay.
BLOCK = 1200


def outlines(data_dir: Path, features: list[Feature], taken: set[str], old: BaseGeometry) -> list[today.Outline]:
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    shapely.prepare(old)
    return [r for r in rows if not (r.shape.area > BLOCK and set(r.tags) <= {"building"} and old.contains(r.middle))]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1967) -> list[Building]:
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
            year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(1100, 1250))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for larger ones.
            if year < 1960 and own.random() < 0.3:
                year = max(drawn, int(own.integers(1962, 2015)))
        for burned, fire in fires:
            if burned.contains(row.middle) and year <= fire:
                # The Jewish Quarter lay in ruins until Israel rebuilt it after 1967.
                year = int(own.integers(*RESTORED)) if fire == 1948 else int(own.integers(fire + 1, fire + 30))
        kind, height = looks(row, year, usual, crowded=poor.contains(row.middle), old=in_old, rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, *, crowded: bool, old: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and walls too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.8, 1.35) / 3.1), 1, 12)) * 3.1 + 0.8
    if area < 90:
        height = min(height, 7)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 20)
    if use in HALLS or (area > 2500 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 13))
    if levels and levels < 60:
        height = levels * 3.1 + 0.8
    if tagged and 2 < tagged < 300:
        height = tagged
    if old and year < 1925:
        # Houses of stone around courts, with vaulted rooms and flat roofs, two or three storeys.
        return ("bayed" if rng.random() < 0.45 else "mudbrick"), min(height, 10)
    if year < 1900:
        return "mudbrick", min(height, 8)
    if height > TOWER and year > 1975:
        return ("glass" if rng.random() < 0.25 else "slab"), height
    if crowded and year > 1960:
        # Blocks of bare concrete and rough stone on small plots, many built by their owners without a permit.
        return "dusty", min(height, 16)
    if year < 1950:
        # Houses and villas of dressed stone of the late Ottoman years and the Mandate.
        return ("villa" if rng.random() < 0.55 else "khedival"), height
    if use in HOUSES and height < 9:
        return "villa", height
    # Blocks of flats faced with Jerusalem stone, with balconies.
    return ("polykatoikia" if rng.random() < 0.8 else "slab"), height
