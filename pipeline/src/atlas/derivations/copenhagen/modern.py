"""Today's buildings of Copenhagen, with the years they were built.

Outlines, floors and some years come from OpenStreetMap. A house without a year takes one from the growth of the
built-up ground that satellites saw since 1975 where that is later, and else from rules: what is usual for its floors,
its use and its part of the town (`eras` in content/copenhagen/geography.yaml). The rules are estimates and can be
wrong by decades for a single house. Sheds, garages, carports and the huts of the allotment gardens are left out.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, mansard, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.st_petersburg.modern import AFLOAT, _from_era
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import Edge
from atlas.derivations.stockholm.modern import _by_floors
from atlas.importers.osm import Feature

# Left out besides the sheds and garages: the huts of the allotment gardens, carports and roofs without walls.
LEFT_OUT = {"allotment_house", "carport", "roof", "garages", "construction", "wall", "ruins", "bunker"}
# Square metres, in the middle and beyond it.
SMALLEST = (30, 50)
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 50


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    """Today's buildings but sheds, garages, allotment huts and the landmarks'."""
    out = []
    for o in today.outlines(features, taken):
        use = o.tags["building"]
        if use in SMALL or use in LEFT_OUT or use in AFLOAT:
            continue
        if o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > 4000)]:
            out.append(o)
    return out


def buildings(rows: list[Outline], data_dir: Path, geography: dict, dry: Dry, seed: int = 1167) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    land = dry.many(np.column_stack([x, y]))
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=30)
    edge = Edge(1254)
    eras = [(prep(place.area(e["area"])), [(place.year(a), place.year(b), share) for a, b, share in e["years"]]) for e in geography["eras"]]
    out = []
    for row, drawn, usual, wet in zip(rows, seen.tolist(), mean.tolist(), land.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        year = started(tags, own)
        # The eras and the town's growth are tested at a point moved by about 70 m, so that their straight lines do not
        # show as edges. The first era, the medieval town, keeps its own outline.
        moved = edge.point(row.middle)
        era = next((spans for i, (area, spans) in enumerate(eras) if area.contains(row.middle if i == 0 else moved)), None)
        if year is None:
            reached = growth.year(moved)
            if drawn > SEEN and era is None:
                year = drawn
            elif era is not None and use not in HALLS:
                year = _from_era(era, levels, own)
            else:
                year = _by_floors(levels, use, own)
                if reached is not None and reached > year:
                    year = reached + int(own.integers(0, 15))
                elif reached is None:
                    # Beyond the town of 1935 the satellites' years hold where they saw it built later.
                    year = max(year, min(drawn, int(own.integers(1930, 1965))))
        # Nothing stands on land that was still water.
        if wet > year:
            year = wet + int(own.integers(2, 12))
        kind, height = looks(row, year, usual, levels, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind == "villa" and row.shape.area < 400:
            building = roofed(building, 0.8)
        elif kind in ("canal", "biedermeier") and row.shape.area < 900:
            building = roofed(building, 0.9 if kind == "canal" else 0.55)
        elif kind in ("gruenderzeit", "biedermeier"):
            # Mansard roofs of tile, slate and copper behind the cornices of the blocks.
            building = mansard(building, 2.2, 2.4)
        out.append(building)
    return out


def looks(row: Outline, year: int, usual: float, levels: float | None, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    height = levels * 3.1 + 1.0 if levels and levels < 100 else float(np.clip((usual or 9) * rng.uniform(0.85, 1.25), 3.5, 50))
    if tagged and 2 < tagged < 400 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35)
    if use in HALLS or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office") and (year > 1930 or not levels)):
        if year < 1935 and use in ("industrial", "warehouse", "yes"):
            # The brick warehouses of the harbour and the works of the 19th and early 20th centuries.
            return "redbrick", min(height, rng.uniform(9, 18)) if not levels else height
        return "hall", min(height, rng.uniform(7, 15)) if not levels else height
    if use in HOUSES or (use in ("yes", "residential") and area < 220 and height < 9):
        if year < 1850:
            return "timbered", min(height, 7)
        return ("villa" if rng.random() < 0.65 else "semi"), min(height, 9)
    if height > TOWER and year > 1990:
        return ("glass" if rng.random() < 0.5 else "flats"), height
    if year < 1730:
        return "canal", height
    if year < 1860:
        return "biedermeier", height
    if year < 1915:
        return "gruenderzeit", height
    if year < 1965:
        # The blocks of flats of red and yellow brick around green yards, of the 1910s to 1960s.
        return "council", height
    if year < 1985:
        return ("panel" if rng.random() < 0.5 else "slab"), height
    return ("flats" if rng.random() < 0.75 else "glass"), height
