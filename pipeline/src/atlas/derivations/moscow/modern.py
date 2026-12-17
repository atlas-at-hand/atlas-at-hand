"""Today's buildings of Moscow, with the years they were built.

Outlines, floors and many years come from OpenStreetMap. A house without a year takes one from the growth of the
built-up ground that satellites saw since 1975 where that is later, and else from rules: what is usual for its floors,
its use and its part of the town. The rules are estimates and can be wrong by decades for a single house.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out: square metres in the old town and beyond it.
SMALLEST = (30, 45)
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 60


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'."""
    out = []
    for o in today.outlines(features, taken):
        # Walls drawn as buildings, and the grounds of monasteries drawn as one.
        if o.tags["building"] in SMALL or o.tags["building"] in ("garages", "construction", "wall") or (o.tags["building"] in ("monastery", "convent") and o.shape.area > 4000):
            continue
        if o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > 3500)]:
            out.append(o)
    return out


def _by_floors(levels: float | None, use: str, inner: bool, rng: np.random.Generator) -> int:
    """A year that is usual for a block of flats of so many floors, outside the old town."""
    if levels is None:
        levels = 5 if use in ("apartments", "residential") else 3
    if use in HOUSES:
        return int(rng.integers(1900, 2015))
    if levels <= 3:
        return int(rng.triangular(1930, 1955, 1995))
    if levels <= 5:
        # Five floors without a lift: the flats of the late 1950s and the 1960s.
        return int(rng.triangular(1956, 1962, 1970)) if not inner or rng.random() < 0.3 else int(rng.integers(1895, 1960))
    if levels <= 8:
        return int(rng.triangular(1936, 1955, 1975))
    if levels <= 12:
        return int(rng.triangular(1963, 1972, 1990))
    if levels <= 17:
        return int(rng.triangular(1968, 1980, 1998))
    if levels <= 25:
        return int(rng.triangular(1980, 1998, 2015))
    return int(rng.integers(1998, 2024))


def buildings(rows: list[Outline], data_dir: Path, geography: dict, seed: int = 1957) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=30)
    inner = prep(place.area(geography["old"]))
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        in_old = inner.contains(row.middle)
        year = started(tags, own)
        if year is None:
            reached = growth.year(row.middle)
            if drawn > SEEN and not in_old:
                year = drawn
            elif in_old:
                # Most houses of the old town are from the years between the railways and the First World War, or of the 1930s to 1950s.
                throw = own.random()
                year = int(own.integers(1880, 1915)) if throw < 0.45 else int(own.integers(1815, 1880)) if throw < 0.6 else int(own.integers(1930, 1960)) if throw < 0.85 else int(own.integers(1960, 2015))
                if levels and levels > 9:
                    year = max(year, int(own.integers(1935, 2015)))
            else:
                year = _by_floors(levels, use, in_old, own)
                if reached is not None and reached > year:
                    year = reached + int(own.integers(0, 15))
        kind, height = looks(row, year, usual, levels, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        # Small old houses have roofs that slope.
        if kind in ("log", "pastel") and row.shape.area < 900:
            building = roofed(building, 0.45 if kind == "pastel" else 0.9)
        out.append(building)
    return out


def looks(row: Outline, year: int, usual: float, levels: float | None, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    height = levels * 3.1 + 1.0 if levels and levels < 100 else float(np.clip((usual or 9) * rng.uniform(0.8, 1.3), 3.5, 60))
    if tagged and 2 < tagged < 400 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 7 + area**0.5 * 0.35)
    if use in HALLS or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office")):
        return "hall", min(height, rng.uniform(8, 16)) if not levels else height
    if use in HOUSES and year < 1930:
        return ("log" if rng.random() < 0.7 else "pastel"), min(height, 8)
    if height > TOWER and year > 1995:
        return ("glass" if rng.random() < 0.6 else "flats"), height
    if year < 1870:
        return "pastel", height
    if year < 1918:
        return ("umbertine" if rng.random() < 0.6 else "pastel"), height
    if year < 1932:
        return "block", height
    if year < 1958:
        return "stalinka", height
    if year < 1992:
        return "panel", height
    return ("flats" if rng.random() < 0.7 else "block"), height
