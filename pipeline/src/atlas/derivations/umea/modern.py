"""Today's buildings of Umeå, with the years they were built.

Outlines, floors and some years come from OpenStreetMap. A house without a year takes one from the growth of the
built-up ground that satellites saw since 1975 where that is later, and else from rules: what is usual for its floors,
its use and its part of the town (`eras` in content/umea/geography.yaml). The rules are estimates and can be wrong by
decades for a single house. Stockholm's modern.py does the same; the looks here follow a town that was of timber until
the 1930s.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.prepared import prep

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, Outline, dice, number, started
from atlas.derivations.st_petersburg.modern import _from_era
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.umea.fabric import Edge

# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 40


def _by_floors(levels: float | None, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of so many floors outside the old town."""
    if use in HOUSES:
        return int(rng.triangular(1920, 1965, 2015))
    if levels is None:
        levels = 3 if use in ("apartments", "residential") else 2
    if levels <= 2:
        return int(rng.triangular(1930, 1965, 2015))
    if levels <= 4:
        # The slabs of three and four floors of the 1950s, and the low blocks of the 1960s and 1970s.
        return int(rng.triangular(1945, 1962, 1990))
    if levels <= 8:
        return int(rng.triangular(1955, 1970, 2018))
    return int(rng.triangular(1965, 2005, 2022))


# Square metres: a building larger than this is a block of shops or offices, not a house of its era.
LARGE = 1500.0


def buildings(rows: list[Outline], data_dir: Path, geography: dict, dry: Dry, seed: int = 1622) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    land = dry.many(np.column_stack([x, y]))
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=20)
    edge = Edge()
    eras = [(prep(place.area(e["area"])), [(place.year(a), place.year(b), share) for a, b, share in e["years"]]) for e in geography["eras"]]
    dated = geography.get("dated", {})
    out = []
    for row, drawn, usual, wet in zip(rows, seen.tolist(), mean.tolist(), land.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        year = dated.get(row.name.split(".")[0]) or started(tags, own)
        # The outlines of the eras and of the town's growth are tested at a point moved from the house by about 45 m, so
        # that their straight lines do not show as edges of the built-up town.
        moved = edge.point(row.middle)
        era = next((spans for area, spans in eras if area.contains(moved)), None)
        if year is None:
            reached = edge.reached(growth, row.middle)
            if drawn > SEEN and era is None:
                year = drawn
            elif era is not None and use not in HALLS and row.shape.area < LARGE:
                year = _from_era(era, levels, own)
            else:
                year = _by_floors(levels, use, own)
                if reached is not None and reached > year:
                    year = reached + int(own.integers(0, 15))
                elif reached is None:
                    # Beyond the town of 1960 the satellites' years hold where they saw it built later.
                    year = max(year, min(drawn, int(own.integers(1945, 1975))))
        # Nothing stands on land that was still under the sea.
        if wet > year:
            year = wet + int(own.integers(2, 12))
        kind, height = looks(row, year, usual, levels, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind in ("swedish_red", "villa", "swedish_plastered", "swedish_log") and row.shape.area < 600:
            building = roofed(building, 0.8)
        elif kind in ("biedermeier", "gruenderzeit") and row.shape.area < 900:
            building = roofed(building, 0.5)
        out.append(building)
    return out


def looks(row: Outline, year: int, usual: float, levels: float | None, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    height = levels * 3.1 + 1.0 if levels and levels < 100 else float(np.clip((usual or 7) * rng.uniform(0.85, 1.2), 3.2, 45))
    if tagged and 2 < tagged < 300 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35)
    if use in HALLS or (area > 2500 and use in ("yes", "industrial", "university", "school", "hospital", "office") and (year > 1930 or not levels)):
        if year < 1935 and use in ("industrial", "warehouse", "yes"):
            return "redbrick", min(height, rng.uniform(8, 15)) if not levels else height
        if use in ("barn", "stable", "farm_auxiliary") and year < 1960:
            return "swedish_red", min(height, 9)
        return "hall", min(height, rng.uniform(6, 13)) if not levels else height
    if use in HOUSES or (use in ("yes", "residential") and area < 220 and height < 9):
        if year < 1930:
            return "swedish_red", min(height, 8)
        return ("villa" if rng.random() < 0.7 else "semi"), min(height, 8)
    if height > TOWER and year > 1990:
        return ("glass" if rng.random() < 0.5 else "flats"), height
    if year < 1888:
        return "swedish_red", min(height, 9)
    if year < 1930:
        # The rebuilt town: houses of timber in light colours, and some of plastered brick on the main streets.
        return ("swedish_plastered", min(height, 11)) if height < 12 and rng.random() < 0.75 else ("biedermeier", height)
    if year < 1948:
        # The functionalist blocks of the 1930s and 1940s, plastered in light colours.
        return "gemeindebau", height
    if year < 1965:
        # Slabs and point blocks of yellow and red brick.
        return "council", height
    if year < 1980:
        return ("panel" if rng.random() < 0.5 else "slab"), height
    return ("flats" if rng.random() < 0.7 else "block"), height
