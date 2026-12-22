"""Today's buildings of Oaxaca and its valley, with the years they were built.

Their outlines come from Overture Maps, almost all of them drawn by computers from satellite pictures (cleaned as in
mexico_city/modern.py), since OpenStreetMap has hardly any houses here. In the old city and the quarters of before 1975
hand-drawn outlines give the year, and elsewhere satellites (city/built.py). Heights are the mean of the houses in each
hectare, seen from space, and houses keep to one or two floors.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import dice, started
from atlas.derivations.mexico_city import modern as mexico_city
from atlas.importers.osm import Feature

SOURCE_ID = "overture-monte-alban-2026"
# Further out, outlines lose the corners that do not show, and sheds are left out: metres from the middle, tolerance, and the smallest area.
DETAIL = ((4_000, 1.0, 44), (8_000, 2.0, 65), (99_000, 3.0, 95))
# Of the old city's houses today, this share is older than the earthquake of 1931, most of it of the 19th century. The rest came after it.
KEPT, OLD, REBUILT = 0.5, (1700, 1850, 1930), (1932, 1960, 2008)
TILES = 0.42


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    return mexico_city.outlines(data_dir, features, taken, SOURCE_ID, DETAIL)


def looks(row: today.Outline, year: int, usual: float, *, old: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. The old city stays at one or two floors, painted, and tagged floors win over the mean."""
    kind, height = mexico_city.looks(row, max(year, 1950), usual, rng=rng)
    if kind in ("church", "hall"):
        return kind, height
    if old or year < 1950:
        return ("courtyard" if year < 1870 else "painted"), min(height, float(rng.uniform(4.2, 5.6) if rng.random() < 0.6 else rng.uniform(7, 9)))
    if row.shape.area < 600 and not row.tags.get("building:levels") and not row.tags.get("height"):
        # The mean of a hectare is too rough for single houses, and hardly any here has more than two floors.
        height = min(height, float(rng.choice([3.6, 6.6, 9.6], p=[0.5, 0.44, 0.06])))
    return kind, min(height, 21.0)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1931) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    grown = mexico_city.front(geography["later"], x, y, np.random.default_rng(seed))
    out = []
    for row, drawn, usual, reached in zip(rows, seen.tolist(), mean.tolist(), grown.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*(OLD if own.random() < KEPT else REBUILT)))
        else:
            year = drawn if np.isnan(reached) else int(reached)
            # Many houses of the first years of a quarter made way for higher ones.
            if year < 1970 and own.random() < 0.45:
                year = max(drawn, int(own.integers(1972, 2012)))
        year = min(year, place.NOW)
        kind, height = looks(row, year, usual, old=in_old, rng=own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        # Under tiles in the old city, and under flat roofs of concrete elsewhere.
        if (in_old and year < 1960) or year < 1940:
            building = roofed(building, TILES)
        out.append(building)
    return out
