"""Today's buildings of Vilnius, with the years they were built.

Outlines, floors and a few years come from OpenStreetMap. A house without a year takes one from its part of the town
(`eras` in content/vilnius/geography.yaml), from the growth of the built-up ground that satellites saw since 1975 where
that is later, or from rules for its floors and its use. The rules are estimates and can be wrong by decades for a
single house.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, mansard, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.st_petersburg.modern import AFLOAT
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import Edge
from atlas.importers.osm import Feature

# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 45
# Soviet Vilnius built houses of up to 16 floors, and higher only the Hotel Lietuva, which is a landmark. A house of more
# than 17 floors or 55 metres without a year of its own is one of the towers of the business district or the new housing,
# from these years.
HIGH_RISE, HIGH_RISE_YEARS = (17, 55.0), (1998, 2020)
# The blocks on German Street, built in the style of socialist realism in the 1950s (`stalinist` in the geography).
STALINIST = (1950, 1958)
# The smallest outlines kept, in square metres, within 4 km of the middle and beyond: the timber suburbs and the garden
# plots around the city have many small sheds and summer houses.
SMALLEST = (30, 60)


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'."""
    out = []
    for o in today.outlines(features, taken):
        if o.tags["building"] in SMALL or o.tags["building"] in ("garages", "construction", "wall") or o.tags["building"] in AFLOAT:
            continue
        if o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > 4000)]:
            out.append(o)
    return out


def _from_era(spans: list[tuple[int, int, float]], levels: float | None, rng: np.random.Generator) -> int:
    """A year from the spans of a part of the town. A house of more than five floors is from the 1950s or later."""
    throw, total, year = rng.random(), 0.0, int(rng.integers(1960, 2020))
    for start, end, share in spans:
        total += share
        if throw < total:
            year = int(rng.integers(start, end))
            break
    if levels and levels > 5:
        year = max(year, int(rng.integers(1955, 1965)))
    return year


def _by_floors(levels: float | None, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of so many floors outside the old towns."""
    if use in HOUSES:
        return int(rng.triangular(1905, 1975, 2020))
    if levels is None:
        levels = 4 if use in ("apartments", "residential") else 3
    if levels <= 2:
        return int(rng.triangular(1920, 1965, 2015))
    if levels <= 4:
        # The blocks of brick of the 1950s and the low ones of the 1990s and 2000s.
        return int(rng.triangular(1950, 1960, 2015))
    if levels <= 6:
        return int(rng.triangular(1955, 1968, 2020))
    if levels <= 12:
        # The blocks of large panels of the 1960s to 1980s: Žirmūnai, Lazdynai, Karoliniškės, Fabijoniškės.
        return int(rng.triangular(1965, 1978, 2015))
    return int(rng.triangular(1970, 1980, 2022))


def buildings(rows: list[Outline], data_dir: Path, geography: dict, dry: Dry, seed: int = 1323) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    land = dry.many(np.column_stack([x, y]))
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=30)
    edge = Edge()
    eras = [(prep(place.area(e["area"])), [(place.year(a), place.year(b), share) for a, b, share in e["years"]]) for e in geography["eras"]]
    stalinist = prep(place.area(geography["stalinist"]))
    dated = geography.get("dated", {})
    out = []
    for row, drawn, usual, wet in zip(rows, seen.tolist(), mean.tolist(), land.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        year = dated.get(row.name.split(".")[0]) or started(tags, own)
        known = year is not None
        # The eras are tested at a point moved from the house by about 70 m, so that their straight lines do not show as
        # edges. The first one, the walled town, keeps its own outline.
        moved = edge.point(row.middle)
        era = next((spans for i, (area, spans) in enumerate(eras) if area.contains(row.middle if i < 1 else moved)), None)
        planned = stalinist.contains(row.middle)
        if year is None:
            reached = edge.reached(growth, row.middle)
            if planned and use not in HALLS and use not in HOUSES:
                year = int(own.integers(*STALINIST)) if (levels or 4) <= 6 else _by_floors(levels, use, own)
            elif drawn > SEEN and era is None:
                year = drawn
            elif era is not None and use not in HALLS:
                year = _from_era(era, levels, own)
            else:
                year = _by_floors(levels, use, own)
                if reached is not None and reached > year:
                    year = reached + int(own.integers(0, 15))
                elif reached is None:
                    # Beyond the city of 1939 the satellites' years hold where they saw it built later.
                    year = max(year, min(drawn, int(own.integers(1950, 1975))))
        tall = (levels or 0) > HIGH_RISE[0] or (number(tags.get("height")) or 0) > HIGH_RISE[1]
        if tall and not known:
            year = max(year, int(own.integers(*HIGH_RISE_YEARS)))
        # Nothing stands on land that was still water.
        if wet > year:
            year = wet + int(own.integers(2, 12))
        kind, height = looks(row, year, usual, levels, planned, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind in ("plastered", "villa", "semi") and row.shape.area < 400:
            building = roofed(building, 0.8)
        elif kind in ("medieval", "biedermeier") and row.shape.area < 900:
            building = roofed(building, 0.7 if kind == "medieval" else 0.5)
        elif kind == "stalinka":
            building = roofed(building, 0.45)
        elif kind in ("gruenderzeit", "biedermeier", "medieval"):
            # Roofs of tin and tiles over the blocks of the old town, behind their attics and cornices.
            building = mansard(building, 2.2, 2.4)
        out.append(building)
    return out


def looks(row: Outline, year: int, usual: float, levels: float | None, planned: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    height = levels * 3.2 + 1.0 if levels and levels < 100 else float(np.clip((usual or 9) * rng.uniform(0.85, 1.25), 3.5, 50))
    if tagged and 2 < tagged < 400 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35)
    if use in HALLS or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office") and (year > 1930 or not levels)):
        if year < 1935 and use in ("industrial", "warehouse", "yes"):
            # The factories, breweries and warehouses along the railway and the Vilnia.
            return "redbrick", min(height, rng.uniform(9, 18)) if not levels else height
        return "hall", min(height, rng.uniform(7, 15)) if not levels else height
    if use in HOUSES or (use in ("yes", "residential") and area < 220 and height < 9):
        if year < 1920:
            return "plastered", min(height, 8)
        return ("villa" if rng.random() < 0.6 else "semi"), min(height, 9)
    if planned and STALINIST[0] <= year < STALINIST[1] + 2:
        return "stalinka", height
    if height > TOWER and year > 1990:
        return ("glass" if rng.random() < 0.5 else "flats"), height
    if year < 1600:
        return "medieval", height
    if year < 1870:
        return "biedermeier", height
    if year < 1918:
        return "gruenderzeit", height
    if year < 1946:
        # The plastered blocks and the functionalist houses of the years between the wars.
        return "gemeindebau", height
    if year < 1965:
        return "council", height
    if year < 1992:
        return ("panel" if rng.random() < 0.65 else "slab"), height
    return ("flats" if rng.random() < 0.7 else "block"), height
