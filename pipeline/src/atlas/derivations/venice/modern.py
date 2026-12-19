"""Today's buildings of Venice and its mainland, with the years they were built.

Outlines and some floors and years come from OpenStreetMap. A house without a year takes one from the part of the
city it stands in (`eras` in content/venice/geography.yaml): the islands of the old city were rebuilt house by house
over centuries, Sant'Elena, Sacca Fisola and the Lido were built in a few decades, and so were Marghera and much of
Mestre. Elsewhere the year comes from the growth of the built-up ground that satellites saw since 1975, or from what
is usual for the floors of a house on the mainland. The rules are estimates and can be wrong by a century for a house.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.prepared import prep

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.st_petersburg.modern import _from_era

# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
# Outlines smaller than this many square metres are sheds, left out beyond this many metres from the Rialto.
SHED, FAR = 30.0, 3500.0


def outlines(rows: list[Outline]) -> list[Outline]:
    """Today's buildings but sheds, garages and the small huts of the mainland."""
    out = []
    for row in rows:
        use = row.tags["building"]
        if use in SMALL or use in ("garages", "construction", "wall", "houseboat"):
            continue
        if row.shape.area < SHED and np.hypot(row.middle.x, row.middle.y) > FAR:
            continue
        out.append(row)
    return out


def _by_floors(levels: float | None, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of the mainland with so many floors: most of Mestre is of 1950 to 1975."""
    if use in HOUSES:
        return int(rng.triangular(1920, 1965, 2015))
    if levels is None:
        levels = 3
    if levels <= 2:
        return int(rng.triangular(1925, 1965, 2015))
    if levels <= 5:
        return int(rng.triangular(1945, 1962, 1995))
    return int(rng.triangular(1952, 1966, 2010))


def buildings(rows: list[Outline], data_dir: Path, eras: list[tuple], historic, seed: int = 811) -> list[Building]:
    """`eras` are areas, each with spans of years and their shares. `historic` is the area of the old city's houses."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    eras = [(prep(area), spans) for area, spans in eras]
    historic = prep(historic)
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        year = started(tags, own)
        if year is None:
            era = next((spans for area, spans in eras if area.contains(row.middle)), None)
            if era is not None and use not in HALLS:
                year = _from_era(era, levels, own)
            elif drawn > SEEN:
                year = drawn
            else:
                year = max(_by_floors(levels, use, own), min(drawn, int(own.integers(1935, 1965))))
        old = historic.contains(row.middle)
        kind, height = looks(row, year, levels, old, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind in ("venetian", "villa", "umbertine", "church", "farm") or (kind == "flats" and own.random() < 0.6):
            building = roofed(building, 0.45 if kind == "church" else 0.33)
        out.append(building)
    return out


def looks(row: Outline, year: int, levels: float | None, old: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over what is usual."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    if use in CHURCHES:
        kind, height = "church", min(9 + area**0.5 * 0.35, 24)
    elif use in HALLS or (area > 2500 and not old):
        kind, height = "hall", rng.uniform(7, 13)
    elif old and year < 1930:
        # Three or four floors over the water, higher along the Grand Canal and in the Ghetto.
        kind, height = "venetian", rng.uniform(10, 15) if area > 120 else rng.uniform(7, 11)
    elif use in HOUSES or area < 150:
        kind, height = "villa", rng.uniform(5.5, 9)
    elif year < 1930:
        kind, height = "umbertine", rng.uniform(12, 18)
    else:
        kind, height = "flats", rng.uniform(12, 24) if area > 300 else rng.uniform(9, 15)
    if levels and levels < 40:
        height = levels * (3.6 if kind in ("venetian", "umbertine") else 3.1) + 1.0
        if kind == "villa" and levels > 3:
            kind = "flats"
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 150 and not number(tags.get("min_height")):
        height = tagged
    if height > 45 and year > 1960:
        kind = "glass"
    return kind, height
