"""Today's buildings of Hillerød and the country around it, with the years they were built.

Outlines, floors and a few years come from OpenStreetMap. A house without a year takes one by rule: inside the town
drawn by hand, from the year the town reached it or from the share of each age in its part of the town (`eras` in
content/hillerod/geography.yaml); in a farmyard out in the fields, from the years the farms moved out of the villages
after the land reforms; in a village, partly from the old village; elsewhere from the satellites that saw its hectare
built on since 1975, and from rules for its floors and use where they saw little. The rules are estimates and can be
wrong by decades for a single house. Sheds, garages, carports and the huts of the allotment gardens are left out.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.hillerod import fabric
from atlas.derivations.st_petersburg.modern import _from_era
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import Edge
from atlas.derivations.stockholm.modern import _by_floors
from atlas.derivations.washington.fabric import Reach
from atlas.importers.osm import Feature

LEFT_OUT = {"allotment_house", "carport", "roof", "garages", "construction", "wall", "ruins", "bunker", "slurry_tank", "digester", "greenhouse", "farm_auxiliary_small"}
# Square metres: smaller outlines are sheds, in town and out in the country.
SMALLEST = (45, 60)
# Satellites saw less than this many square metres of a hectare built on in 2020: too few to date a house by.
SPARSE = 400
# A house of a farm out in the fields: the years the farms moved out, most around the middle one.
MOVED = (1785, 1820, 1910)


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    """Today's buildings but sheds, garages, allotment huts and the landmarks'."""
    out = []
    for o in today.outlines(features, taken):
        use = o.tags["building"]
        if use in SMALL or use in LEFT_OUT:
            continue
        if o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > 3000)]:
            out.append(o)
    return out


def buildings(rows: list[Outline], features: list[Feature], data_dir: Path, geography: dict, dry: Dry, seed: int = 1622) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    share = built.shares(data_dir, x, y)
    seen = built.years(share, np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    land = dry.many(np.column_stack([x, y]))
    edge = Edge(1622)
    moved = edge.moved(x, y)
    reached, _ = Reach(geography["growth"], [], warp=fabric.WARP).years(np.column_stack(moved))
    eras = [(prep(place.area(e["area"])), [(place.year(a), place.year(b), s) for a, b, s in e["years"]]) for e in geography["eras"]]
    yards = shapely.union_all([place.plane(f.shape) for f in features if f.tags.get("landuse") == "farmyard" and f.shape.geom_type.endswith("Polygon")])
    farmyards = shapely.contains_xy(yards, x, y)
    villages = [(shapely.Point(place.spot(v["at"])), v["radius"], place.year(v.get("old", 1880))) for v in geography["villages"]]
    out = []
    for i, row in enumerate(rows):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        year = started(tags, own)
        big = row.shape.area > 450 or use in HALLS
        if year is None:
            at = shapely.Point(moved[0][i], moved[1][i])
            era = next((spans for area, spans in eras if area.contains(at)), None)
            village = next((old for middle, r, old in villages if middle.distance(row.middle) < r), None)
            if not np.isnan(reached[i]):
                if era is not None and use not in HALLS:
                    year = max(_from_era(era, levels, own), int(reached[i]))
                else:
                    year = max(_by_floors(levels, use, own), int(reached[i]) + int(own.integers(0, 20)))
            elif farmyards[i] and not big:
                year = int(own.triangular(*MOVED))
            elif farmyards[i]:
                year = int(own.triangular(1950, 1975, 2015))
            elif village is not None and not big and own.random() < 0.4:
                year = int(own.integers(1780, village))
            elif share[i, -1] >= SPARSE:
                year = int(seen[i])
            else:
                year = int(own.triangular(1850, 1950, 2015)) if use in HOUSES or use == "yes" else _by_floors(levels, use, own)
        # Nothing stands on land that was still water.
        if land[i] > year:
            year = int(land[i]) + int(own.integers(2, 12))
        kind, height = looks(row, year, float(mean[i]), levels, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind in ("villa", "semi", *fabric.TIMBERED, "danish_brick") and row.shape.area < 450:
            building = roofed(building, 1.1 if kind == "danish_thatched" else 0.8 if kind != "semi" else 0.6)
        elif kind == "biedermeier" and row.shape.area < 900:
            building = roofed(building, 0.6)
        out.append(building)
    return out


def looks(row: Outline, year: int, usual: float, levels: float | None, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    height = levels * 3.0 + 1.5 if levels and levels < 60 else float(np.clip((usual or 6) * rng.uniform(0.8, 1.2), 3.5, 40))
    if tagged and 2 < tagged < 200 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35)
    if use in HALLS or (area > 2500 and use in ("yes", "industrial", "school", "hospital", "office", "commercial", "university")):
        if year < 1935 and use in ("industrial", "warehouse", "yes"):
            return "redbrick", min(height, rng.uniform(7, 12)) if not levels else height
        return "hall", min(height, rng.uniform(5, 11)) if not levels else height
    if use in HOUSES or (use in ("yes", "residential") and area < 260 and height < 9):
        if year < 1860:
            # Half-timbered under tiles, a fifth of them still under straw, as many old farmhouses are.
            return ("danish_thatched" if rng.random() < 0.2 else "danish_tiled"), min(height, 6.5)
        if year < 1900:
            return "danish_brick", min(height, 8)
        if use == "terrace" or (use in ("yes", "residential") and area > 300):
            return "semi", min(height, 8)
        return "villa", min(max(height, 4.5), 8.5)
    if year < 1860:
        return "biedermeier", height
    if year < 1915:
        return "plastered", height
    if year < 1965:
        # The blocks of flats of red and yellow brick of the 1920s to 1960s.
        return "council", height
    if year < 1985:
        return ("slab" if rng.random() < 0.6 else "panel"), height
    return ("flats" if rng.random() < 0.8 else "glass"), height
