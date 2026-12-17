"""Today's buildings of Cusco, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures. Hardly any has a year or a height. In the old city and the quarters of before 1975 hand-drawn outlines give
the year, and elsewhere satellites (city/built.py). Heights are the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.cairo import modern as cairo
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.derivations.mexico_city.modern import front
from atlas.importers.osm import Feature

SOURCE_ID = "overture-cusco-2026"
# The old city burned in 1536 and fell in the earthquakes of 1650 and 1950. Of its houses today, this share was
# built between the first two years, and the rest between the others.
KEPT, COLONIAL, REBUILT = 0.45, (1650, 1890), (1890, 1955, 2010)
# Higher than this only with steel and lifts.
TOWER = 36
# Red tiles on the houses of the old city, which its rules have asked for since 1983.
TILES = 0.5


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    return cairo.outlines(data_dir, features, taken, SOURCE_ID)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1950) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    grown = front(geography["later"], x, y, np.random.default_rng(seed))
    out = []
    for row, drawn, usual, reached in zip(rows, seen.tolist(), mean.tolist(), grown.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.integers(*COLONIAL)) if own.random() < KEPT else int(own.triangular(*REBUILT))
        else:
            year = drawn if np.isnan(reached) else int(reached)
            # Many houses of the first years of a quarter made way for higher ones.
            if year < 1975 and own.random() < 0.4:
                year = max(drawn, int(own.integers(1978, 2015)))
        year = min(year, place.NOW)
        kind, height = looks(row, year, usual, old=in_old, rng=own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if in_old or year < 1950:
            building = roofed(building, TILES)
        out.append(building)
    return out


def looks(row: today.Outline, year: int, usual: float, *, old: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 6) * rng.uniform(0.8, 1.4) / 2.9), 1, 12)) * 2.9 + 0.6
    if area < 80:
        height = min(height, 9)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 20)
    if use in HALLS or (area > 2200 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(6, 12))
    if old or year < 1950:
        # The old city keeps to two or three floors.
        height = min(height, round(rng.uniform(1.6, 3.4)) * 3.3)
    if levels and levels < 40:
        height = levels * 2.9 + 0.8
    if tagged and 2 < tagged < 120:
        height = tagged
    if year < 1890:
        return "courtyard", min(height, 11)
    if year < 1955:
        return ("plastered" if rng.random() < 0.6 else "courtyard"), min(height, 14)
    if old:
        return ("courtyard" if rng.random() < 0.5 else "plastered"), min(height, 12)
    if height > TOWER and year > 1975:
        return "slab", height
    if height > 15:
        return ("flats" if rng.random() < 0.6 else "painted"), height
    # Houses that their owners built of brick and concrete and raised floor by floor, bare or painted.
    throw = rng.random()
    return ("redbrick" if throw < 0.55 else "painted" if throw < 0.85 else "dusty"), height
