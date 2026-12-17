"""Today's buildings of St Petersburg, with the years they were built.

Outlines, floors and some years come from OpenStreetMap. A house without a year takes one from the growth of the
built-up ground that satellites saw since 1975 where that is later, and else from rules: what is usual for its floors,
its use and its part of the town (`eras` in content/st_petersburg/geography.yaml). The rules are estimates and can be
wrong by decades for a single house.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, mansard, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.moscow.modern import _by_floors
from atlas.derivations.st_petersburg.waters import Dry
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out: square metres in the centre and beyond it.
SMALLEST = (30, 45)
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 60
# Ships and boats moored as museums or homes are not houses.
AFLOAT = {"ship", "boat", "houseboat"}


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'."""
    out = []
    for o in today.outlines(features, taken):
        if o.tags["building"] in SMALL or o.tags["building"] in ("garages", "construction", "wall") or o.tags["building"] in AFLOAT:
            continue
        if o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > 4000)]:
            out.append(o)
    return out


def buildings(rows: list[Outline], data_dir: Path, geography: dict, dry: Dry, seed: int = 1703) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    land = dry.many(np.column_stack([x, y]))
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=30)
    # Parts of the town where most houses without a year of their own are of some years: the shares of each span.
    eras = [(prep(place.area(e["area"])), [(place.year(a), place.year(b), share) for a, b, share in e["years"]]) for e in geography["eras"]]
    # Buildings whose year the map lacks but the geography gives.
    dated = geography.get("dated", {})
    out = []
    for row, drawn, usual, wet in zip(rows, seen.tolist(), mean.tolist(), land.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        year = dated.get(row.name.split(".")[0]) or started(tags, own)
        era = next((spans for area, spans in eras if area.contains(row.middle)), None)
        if year is None:
            reached = growth.year(row.middle)
            if drawn > SEEN and era is None:
                year = drawn
            elif era is not None and use not in HALLS:
                year = _from_era(era, levels, own)
            else:
                year = _by_floors(levels, use, False, own)
                if reached is not None and reached > year:
                    year = reached + int(own.integers(0, 15))
                elif reached is None:
                    # Beyond the town of 1914 the satellites' years hold, or the years after the Revolution when they saw it built by 1975.
                    year = max(year, min(drawn, int(own.integers(1925, 1960))))
        # Nothing stands on land that was still water.
        if wet > year:
            year = wet + int(own.integers(2, 12))
        kind, height = looks(row, year, usual, levels, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind == "log" and row.shape.area < 400:
            building = roofed(building, 0.8)
        elif kind == "pastel" and row.shape.area < 900:
            building = roofed(building, 0.45)
        elif kind in ("gruenderzeit", "pastel"):
            # Low roofs of iron over the blocks of the centre, behind their cornices.
            building = mansard(building, 2.2, 2.0)
        out.append(building)
    return out


def _from_era(spans: list[tuple[int, int, float]], levels: float | None, rng: np.random.Generator) -> int:
    throw, total = rng.random(), 0.0
    for start, end, share in spans:
        total += share
        if throw < total:
            year = int(rng.integers(start, end))
            break
    else:
        year = int(rng.integers(1960, 2020))
    if levels and levels > 7:
        # Few houses before the Revolution had more than seven floors.
        year = max(year, int(rng.integers(1955, 2015)))
    return year


def looks(row: Outline, year: int, usual: float, levels: float | None, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    height = levels * 3.3 + 1.0 if levels and levels < 100 else float(np.clip((usual or 10) * rng.uniform(0.85, 1.25), 3.5, 60))
    if tagged and 2 < tagged < 500 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35)
    if use in HALLS or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office") and (year > 1930 or not levels)):
        if year < 1930 and use in ("industrial", "warehouse", "yes"):
            # The brick works and stores of the 19th century.
            return "redbrick", min(height, rng.uniform(9, 18)) if not levels else height
        return "hall", min(height, rng.uniform(8, 16)) if not levels else height
    if use in HOUSES and year < 1930:
        return ("log" if rng.random() < 0.75 else "pastel"), min(height, 8)
    if height > TOWER and year > 1995:
        return ("glass" if rng.random() < 0.5 else "flats"), height
    if year < 1840:
        return "pastel", height
    if year < 1918:
        return ("gruenderzeit" if rng.random() < 0.75 else "pastel"), height
    if year < 1932:
        return "block", height
    if year < 1958:
        return "stalinka", height
    if year < 1992:
        return "panel", height
    return ("flats" if rng.random() < 0.7 else "block"), height
