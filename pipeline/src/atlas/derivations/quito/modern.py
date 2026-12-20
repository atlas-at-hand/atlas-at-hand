"""Today's buildings of Quito, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures, and their looks from Cusco's (cusco/modern.py). In the old city and the quarters of before 1975 hand-drawn
outlines give the year, and elsewhere satellites (city/built.py). Heights are tagged floors where OpenStreetMap has them,
and otherwise the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.cairo import modern as cairo
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import dice, started
from atlas.derivations.cusco.modern import TILES, looks
from atlas.derivations.mexico_city.modern import front
from atlas.importers.osm import Feature

SOURCE_ID = "overture-quito-2026"
# Of the old city's houses today, this share is colonial, built between the first two years; the rest is of the republic,
# much of it after the earthquake of 1868, with the most around the middle year.
KEPT, COLONIAL, REBUILT = 0.45, (1650, 1868), (1868, 1915, 2005)


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    return cairo.outlines(data_dir, features, taken, SOURCE_ID)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1978) -> list[Building]:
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
