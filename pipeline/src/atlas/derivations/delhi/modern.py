"""Today's buildings of Delhi, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures. Hardly any has a year or a height. In the old city and the quarters of before 1962 hand-drawn outlines give
the year, and elsewhere satellites (city/built.py). Heights are the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.cairo import modern as cairo
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-delhi-2026"
# In the old city most houses of today came after the first of these years and before the last.
REBUILT = (1880, 1965, 2008)
# One old house in so many still stands.
KEPT = 0.06
# Square metres. Larger buildings of the old city are not among the old houses that still stand.
OLDEST = 800
# Higher than this only with steel and lifts.
TOWER = 42


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    """Overture's outlines, without those that OpenStreetMap has since turned into building sites, such as on the Central Vista."""
    sites = {f.id for f in features if f.tags.get("landuse") == "construction" and "building" not in f.tags}
    return cairo.outlines(data_dir, features, taken | sites, SOURCE_ID)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1931) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=20)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    capital = prep(place.area(geography["later"][2]["areas"][0]))
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            # Only houses are this old. The large halls of the old city, such as its Town Hall, came with the British.
            kept = own.random() <= KEPT and row.shape.area < OLDEST
            year = int(own.integers(1700, 1857)) if kept else int(own.triangular(*REBUILT))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for higher ones.
            if year < 1950 and own.random() < 0.4 and not capital.contains(row.middle):
                year = max(drawn, int(own.integers(1955, 2010)))
        kind, height = looks(row, year, usual, bungalow=capital.contains(row.middle), rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, *, bungalow: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 9) * rng.uniform(0.8, 1.4) / 3), 1, 14)) * 3 + 0.6
    if area < 80:
        height = min(height, 13)
    if use in CHURCHES:
        return "khedival", min(6 + area**0.5 * 0.3, 18)
    if use in HALLS or (area > 2200 and use in ("yes", "university", "school", "hospital", "government", "office")):
        return "hall", min(height, rng.uniform(7, 14))
    if year < 1950:
        # What is higher today came later, but few of its years are known.
        height = min(height, round(rng.uniform(2, 5.4)) * 3.4)
    if levels and levels < 80:
        height = levels * 3.1 + 0.8
    if tagged and 2 < tagged < 290:
        height = tagged
    if bungalow and year < 1960 and height < 12:
        # The white bungalows of New Delhi in their gardens.
        return "villa", min(height, rng.uniform(5.5, 8))
    if year < 1870:
        return "bayed", min(height, 14)
    if year < 1945:
        return ("villa" if use in HOUSES or height < 8 else "khedival"), height
    if height > TOWER and year > 1980:
        return ("glass" if rng.random() < 0.35 else "slab"), height
    # Bare brick in the villages and the colonies that grew without a plan, plaster and paint elsewhere.
    throw = rng.random()
    return ("redbrick" if throw < 0.3 else "flats" if throw < 0.45 else "dusty"), height
