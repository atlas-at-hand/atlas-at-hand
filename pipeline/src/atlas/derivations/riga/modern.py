"""Today's buildings of Riga, with the years they were built.

Outlines come from OpenStreetMap. In the city of Riga the state's cadastre (importers/vzd_cadastre.py) says for most of
them when they were first used, how many floors they have and what their walls are of. It gives many of the older houses
a round year, which is an inventory's estimate, so those are spread over the years around it. A building that the
cadastre does not know, or outside the city, takes a year from its part of the town (`eras` in
content/riga/geography.yaml), from the growth that satellites saw since 1975, or from rules for its floors and its use.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import prep

from atlas.derivations.city import built, lock, place, today
from atlas.derivations.city.buildings import Building, mansard, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.riga.fabric import timber
from atlas.derivations.st_petersburg.modern import AFLOAT
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.vilnius.modern import _by_floors, _from_era
from atlas.fetch import raw_path
from atlas.importers import vzd_cadastre
from atlas.importers.osm import Feature

# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 45
# The smallest outlines kept, in square metres, within 4 km of the middle and beyond: Riga has thousands of sheds and huts
# in its yards and garden plots.
SMALLEST = (32, 60)
# An outline is a building of the cadastre if at least this share of it lies inside.
SAME = 0.45
# By how many years the round years of old houses are spread, before and after them, up to which year.
CENTURIES, HALVES, DECADES, ROUND_UNTIL = (25, 12), (14, 10), (5, 5), 1935
# The first digits of the register's numbers for the use of a building.
ONE_HOME, FLATS, WORKS, CHURCH = ("1110", "1121"), ("1122", "1130", "1211", "1212"), ("125", "124", "1271"), "1272"


@dataclass(frozen=True)
class Known:
    year: int | None
    floors: int | None
    use: str
    walls: str


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'."""
    out = []
    for o in today.outlines(features, taken):
        if o.tags["building"] in SMALL or o.tags["building"] in ("garages", "construction", "wall") or o.tags["building"] in AFLOAT:
            continue
        if o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > 4000)]:
            out.append(o)
    return out


def register(data_dir: Path) -> list[vzd_cadastre.Entry]:
    files = lock(vzd_cadastre.SOURCE_ID)
    return vzd_cadastre.read(*(raw_path(data_dir, files.get(name).sha256) for name in (vzd_cadastre.MAP, vzd_cadastre.REGISTER)))


def known(rows: list[Outline], entries: list[vzd_cadastre.Entry]) -> list[Known | None]:
    """What the cadastre says of each outline."""

    def flat(points: np.ndarray) -> np.ndarray:
        lon, lat = transform(vzd_cadastre.CRS, "EPSG:4326", points[:, 0], points[:, 1])
        return np.column_stack(place.to_plane(np.array(lon), np.array(lat)))

    shapes = shapely.transform(np.array([e.shape for e in entries], dtype=object), flat)
    row, entry = shapely.STRtree(shapes).query([r.shape for r in rows], predicate="intersects")
    share = shapely.area(shapely.intersection(np.array([r.shape for r in rows], dtype=object)[row], shapes[entry]))
    best: dict[int, tuple[float, int]] = {}
    for i, j, area in zip(row.tolist(), entry.tolist(), share.tolist(), strict=True):
        if area > best.get(i, (SAME * rows[i].shape.area, 0))[0]:
            best[i] = (area, j)
    return [Known(e.year, e.floors, e.use, e.walls) if (e := entries[best[i][1]] if i in best else None) else None for i in range(len(rows))]


def spread(year: int, rng: np.random.Generator) -> int:
    """A round year of an old house as one of the years around it."""
    if year > ROUND_UNTIL or year % 10:
        return year
    before, after = CENTURIES if year % 100 == 0 else HALVES if year % 50 == 0 else DECADES
    return min(year + int(rng.integers(-before, after + 1)), ROUND_UNTIL + 4)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, dry: Dry) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    land = dry.many(np.column_stack([x, y]))
    eras = [(prep(place.area(e["area"])), [(place.year(a), place.year(b), share) for a, b, share in e["years"]]) for e in geography["eras"]]
    glacis = prep(place.area(geography["glacis"]["area"]))
    cleared, free = place.year(geography["glacis"]["from"]), place.year(geography["glacis"]["to"])
    dated = geography.get("dated", {})
    out = []
    for row, fact, drawn, usual, wet in zip(rows, known(rows, register(data_dir)), seen.tolist(), mean.tolist(), land.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels")) or (fact and fact.floors) or None
        era = next((spans for area, spans in eras if area.contains(row.middle)), None)
        year = dated.get(row.name.split(".")[0]) or started(tags, own)
        if year is None and fact and fact.year:
            year = spread(fact.year, own)
        if year is None:
            if drawn > SEEN and era is None:
                year = drawn
            elif era is not None and use not in HALLS:
                year = _from_era(era, levels, own)
            else:
                year = max(_by_floors(levels, use, own), min(drawn, 1960))
        # Nothing stood on the open ground before the ramparts, and nothing stands on land that was still water.
        if cleared <= year < free and glacis.contains(row.middle):
            year = free + int(own.integers(2, 15))
        if wet > year:
            year = wet + int(own.integers(2, 12))
        kind, height = looks(row, fact, year, usual, levels, own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(_roof(building, row.shape.area))
    return out


def _roof(building: Building, area: float) -> Building:
    kind = building.kind
    if kind in ("plastered", "villa", "semi", "wooden", "pastel", "log") and area < 450:
        return roofed(building, 0.8)
    if kind in ("medieval", "biedermeier") and area < 900:
        return roofed(building, 1.1 if kind == "medieval" else 0.6)
    if kind == "stalinka" or (kind == "gemeindebau" and area < 700):
        return roofed(building, 0.45)
    if kind in ("gruenderzeit", "biedermeier", "medieval"):
        return mansard(building, 2.2, 2.4)
    return building


def looks(row: Outline, fact: Known | None, year: int, usual: float, levels: float | None, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    code, walls = (fact.use, fact.walls) if fact else ("", "")
    tagged = number(tags.get("height"))
    storey = 2.9 if 1955 < year < 1992 else 3.6 if year < 1918 else 3.1
    height = levels * storey + 1.0 if levels and levels < 100 else float(np.clip((usual or 8) * rng.uniform(0.8, 1.2), 3.5, 40))
    if tagged and 2 < tagged < 400 and not number(tags.get("min_height")):
        height = tagged
    if use in CHURCHES or (code == CHURCH and area < 1500 and use == "yes" and levels is None):
        return "church", min(height, 8 + area**0.5 * 0.35)
    if walls.startswith("Koka") and year < 1945:
        return timber(year, int(rng.integers(0, 1000))), min(height, 9.5)
    halls = use in HALLS or code.startswith(WORKS) or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office") and year > 1930)
    if halls and not code.startswith(FLATS):
        if year < 1935 and not walls.startswith("Met"):
            # The factories, breweries and warehouses of brick.
            return "redbrick", height if levels else min(height, rng.uniform(8, 16))
        return "hall", height if levels else min(height, rng.uniform(6, 13))
    if use in HOUSES or code in ONE_HOME or (not code and use in ("yes", "residential") and area < 220 and height < 9):
        if year < 1920:
            return "plastered", min(height, 9)
        return ("villa" if rng.random() < 0.6 else "semi"), min(height, 9)
    if height > TOWER and year > 1990:
        return ("glass" if rng.random() < 0.4 else "flats"), height
    if year < 1760:
        return "medieval", height
    if year < 1862:
        return "biedermeier", height
    if year < 1918:
        return "gruenderzeit", height
    if year < 1946:
        # The plain and the functionalist blocks of the first republic.
        return "gemeindebau", height
    if year < 1959:
        return "stalinka", height
    if year < 1992:
        if walls.startswith(("Dzelzsbetona", "Vieglbetona")) or (levels or 0) > 5:
            return ("panel" if rng.random() < 0.65 else "slab"), height
        return "council", height
    return ("flats" if rng.random() < 0.7 else "block"), height
