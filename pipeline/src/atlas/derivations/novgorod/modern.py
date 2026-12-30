"""Today's buildings of Novgorod, with the years they were built.

Outlines, floors and some years come from OpenStreetMap. A house without a year takes one from the growth of the
built-up ground that satellites saw since 1975 where that is later, and else from rules: what is usual for its floors,
its use and its part of the town (`eras` in content/novgorod/geography.yaml). The war of 1941 to 1944 left 40 of 2,346
dwellings whole, so no house in the town without a year is older than 1945. The rules are estimates and can be wrong by
decades for a single house.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.prepared import prep

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, Outline, dice, number, started
from atlas.derivations.moscow.modern import looks
from atlas.derivations.st_petersburg.modern import _from_era
from atlas.derivations.umea.fabric import Edge

# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
AFTER_THE_WAR = 1945
# Square metres and metres: an untagged building smaller than this is a dwelling of one family.
COTTAGE, LOW = 230.0, 8.5
# Square metres: a larger one is a shop, a school or a hall rather than a house of its era.
LARGE = 1_800.0


def _by_floors(levels: float | None, cottage: bool, rng: np.random.Generator) -> int:
    """A year that is usual for a building of so many floors outside the ramparts."""
    if cottage:
        return int(rng.triangular(1946, 1975, 2018))
    if levels is None or levels <= 3:
        return int(rng.triangular(1947, 1970, 2010))
    if levels <= 5:
        # Five floors without a lift, of brick and concrete panels, for the workers of the chemical and electronic works.
        return int(rng.triangular(1958, 1968, 1985))
    if levels <= 10:
        return int(rng.triangular(1970, 1984, 2012))
    return int(rng.triangular(1985, 2010, 2023))


def buildings(rows: list[Outline], data_dir: Path, geography: dict, seed: int = 1945) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=20)
    edge = Edge(seed=1945, size=60.0)
    eras = [(prep(place.area(e["area"])), [(place.year(a), place.year(b), share) for a, b, share in e["years"]]) for e in geography["eras"]]
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        tags, use, area = row.tags, row.tags["building"], row.shape.area
        levels = number(tags.get("building:levels"))
        low = (levels or usual / 3.1) * 3.1 < LOW
        cottage = use in HOUSES or (use in ("yes", "residential") and area < COTTAGE and low)
        year = started(tags, own)
        if year is None:
            era = next((spans for area_, spans in eras if area_.contains(row.middle)), None)
            if era is not None and use not in HALLS and area < LARGE:
                year = _from_era(era, levels, own)
            elif drawn > SEEN:
                year = drawn
            else:
                year = _by_floors(levels, cottage, own)
                reached = edge.reached(growth, row.middle)
                if reached is None:
                    # Beyond the town of 1965 the satellites' years hold where they saw it built later.
                    year = max(year, min(drawn, int(own.integers(1960, 1980))))
            year = max(year, AFTER_THE_WAR + int(own.integers(1, 8)))
        kind, height = _looks(row, year, usual, levels, cottage, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind in ("log", "villa", "pastel") and area < 900:
            building = roofed(building, 0.8 if kind == "log" else 0.55)
        out.append(building)
    return out


def _looks(row: Outline, year: int, usual: float, levels: float | None, cottage: bool, rng: np.random.Generator) -> tuple[str, float]:
    if cottage and row.tags["building"] not in CHURCHES:
        height = min(levels * 3.0 + 0.8 if levels else rng.uniform(3.6, 5.6), 9.0)
        # Log houses, many boarded and painted, until brick took over about 1990.
        return ("log" if rng.random() < (0.75 if year < 1990 else 0.25) else "villa"), height
    kind, height = looks(row, year, usual, levels, rng)
    if AFTER_THE_WAR < year < 1960 and kind == "stalinka" and height < 13:
        # The town built from 1945 on had plastered houses of two and three storeys in pale colours.
        kind = "pastel"
    return kind, height
