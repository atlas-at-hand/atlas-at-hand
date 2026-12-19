"""Today's buildings of Budapest, with the years they were built.

Outlines, and for some floors, heights and years, come from OpenStreetMap. A building without a year takes one by rule
from its part of the city: the Inner City and the Grand Boulevard were mostly built from 1870 to 1914, the land out to the
Hungária ring until the 1930s, and Castle Hill in the 18th century on medieval cellars. Further out the growth of the
built-up ground that satellites saw since 1975 dates a house where that is later, and else its floors and use do: blocks
of ten storeys and more are the panel estates of 1965 to 1990. The rules are estimates and can be wrong by decades for a
single house.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out: square metres inside the Hungária ring and beyond it. Far out the smallest
# houses are left out too, which keeps the city's files small.
SMALLEST = (30, 60)
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 55


def outlines(features: list[Feature], taken: set[str], inner: shapely.Geometry) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'."""
    near = prep(inner)
    out = []
    for o in today.outlines(features, taken):
        if o.tags["building"] in SMALL or o.tags["building"] in ("garages", "construction", "wall", "ruins"):
            continue
        if o.shape.area >= SMALLEST[0 if near.contains(o.middle) else 1]:
            out.append(o)
    return out


def _in_zone(zones: dict, at: shapely.Point) -> str | None:
    for name in ("castle", "belvaros", "nagykorut", "hungaria"):
        if zones[name].contains(at):
            return name
    return None


def _by_zone(zone: str, levels: float | None, rng: np.random.Generator) -> int:
    throw = rng.random()
    if zone == "castle":
        return int(rng.integers(1700, 1800)) if throw < 0.75 else int(rng.integers(1800, 1914)) if throw < 0.9 else int(rng.integers(1950, 1990))
    if zone == "belvaros":
        return int(rng.integers(1790, 1860)) if throw < 0.2 else int(rng.integers(1870, 1914)) if throw < 0.8 else int(rng.integers(1920, 1944)) if throw < 0.9 else int(rng.integers(1950, 2015))
    if zone == "nagykorut":
        return int(rng.integers(1820, 1868)) if throw < 0.12 else int(rng.integers(1868, 1914)) if throw < 0.78 else int(rng.integers(1920, 1944)) if throw < 0.9 else int(rng.integers(1950, 2015))
    # Between the Grand Boulevard and the Hungária ring.
    year = int(rng.integers(1885, 1914)) if throw < 0.45 else int(rng.integers(1920, 1944)) if throw < 0.75 else int(rng.integers(1950, 2020))
    if levels and levels >= 9:
        year = max(year, int(rng.integers(1960, 1990)))
    return year


def _by_floors(levels: float | None, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of so many floors, outside the old city."""
    if use in HOUSES or (levels is not None and levels <= 2 and use in ("yes", "residential")):
        throw = rng.random()
        # Family houses of the garden suburbs, the cube houses of the 1960s and 1970s, and those since.
        return int(rng.integers(1900, 1945)) if throw < 0.35 else int(rng.integers(1955, 1985)) if throw < 0.7 else int(rng.integers(1985, 2020))
    if levels is None:
        levels = 4 if use in ("apartments", "residential") else 3
    if levels <= 3:
        return int(rng.triangular(1910, 1960, 2010))
    if levels <= 5:
        return int(rng.triangular(1925, 1960, 2010))
    if levels <= 8:
        return int(rng.triangular(1930, 1965, 2015))
    if levels <= 16:
        # The estates of concrete panels.
        return int(rng.triangular(1965, 1975, 1990))
    return int(rng.integers(1990, 2023))


def buildings(rows: list[Outline], data_dir: Path, zones: dict, growth: Growth) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        zone = _in_zone(zones, row.middle)
        year = started(tags, own)
        if year is None:
            if zone is not None:
                year = _by_zone(zone, levels, own)
            elif drawn > SEEN:
                year = drawn
            else:
                year = _by_floors(levels, use, own)
            reached = growth.year(row.middle)
            if reached is not None and reached > year:
                year = reached + int(own.integers(0, 20))
        kind, height, roof = looks(row, year, usual, levels, zone, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if roof and row.shape.area < 4000:
            building = roofed(building, roof)
            building.height = max(building.height - building.rise * 0.8, 2.6)
        out.append(building)
    return out


def looks(row: Outline, year: int, usual: float, levels: float | None, zone: str | None, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of the roof, or 0 for a flat one. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    home = use in HOUSES or (area < 160 and zone is None)
    guess = (usual or 8) * rng.uniform(0.8, 1.25)
    if zone in ("belvaros", "nagykorut") and not home:
        guess = rng.uniform(17, 24) if year < 1945 else rng.uniform(16, 26)
    height = levels * 3.3 + 1.5 if levels and levels < 90 else float(np.clip(guess, 3.5, 60))
    if tagged and 2 < tagged < 300 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35), 1.0
    if use in HALLS or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office")):
        return "hall", min(height, rng.uniform(7, 14)) if not levels else height, 0.0
    if home:
        if year < 1945:
            return "villa", min(height, 10), 0.8
        return ("semi" if rng.random() < 0.6 else "villa"), min(height, 9), 0.6 if rng.random() < 0.8 else 0.0
    if height > TOWER and year > 1990:
        return "glass", height, 0.0
    if year < 1867:
        return "biedermeier", height, 0.5
    if year < 1918:
        return "gruenderzeit", height, 0.45 if rng.random() < 0.85 else 0.0
    if year < 1948:
        return "gemeindebau", height, 0.35 if rng.random() < 0.5 else 0.0
    if year < 1962:
        return ("stalinka" if height > 12 and year < 1958 else "flats"), height, 0.3 if rng.random() < 0.4 else 0.0
    if year < 1992:
        return ("panel" if height > 20 else "flats"), height, 0.0
    return ("glass" if height > 30 and rng.random() < 0.4 else "flats"), height, 0.0
