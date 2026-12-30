"""Today's buildings of Hong Kong, with the years they were built.

Their outlines come from Overture Maps by Beijing's rules (beijing/modern.py), nearly all of them from OpenStreetMap. About
1,500 have a year there. Those of a large housing estate take the years of the estate, which geography.yaml lists. The
others take their year from their height and from where they stand: hardly anything had more than nine storeys before the late
1950s, or more than thirty before the 1970s, and only a few hundred houses of before the war are left. Nothing stands on won land before it was land.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.beijing import modern as beijing
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import outlines as grown
from atlas.derivations.city.today import dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-hong-kong-2026"
# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the files small.
FAR = ((3500, 60), (5500, 90), (8000, 130), (10500, 200))
# The storeys of a building decide between which years it was probably built, with the likeliest year.
HEIGHTS = ((14.0, (1948, 1968, 2005)), (32.0, (1954, 1965, 1992)), (62.0, (1963, 1980, 2006)), (100.0, (1972, 1990, 2014)), (400.0, (1986, 2003, 2022)))
# Of the low houses where the city stood in 1941, so many are older than the war.
OLD, WAR = 0.06, 1941
# Houses built before these years were no higher than so many metres, unless they say so.
LOW = ((1910, 13.0), (1946, 18.0), (1962, 34.0))
# The roads that can follow an old street.
STREETS = {"trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "service", "pedestrian", "footway", "steps", "trunk_link", "primary_link"}


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    return beijing.outlines(data_dir, features, taken, SOURCE_ID, FAR)


def height(row: today.Outline, mean: float) -> float:
    """The height of a building as its tags say, else the mean of its hectare."""
    return number(row.tags.get("height")) or (number(row.tags.get("building:levels")) or 0) * 3.2 or float(mean)


def estates(features: list[Feature], years: dict[str, list[int]]) -> list[tuple[shapely.Geometry, list[int]]]:
    """The land of the housing estates that geography.yaml names."""
    found = [(place.plane(f.shape), years[name]) for f in features
             if (name := f.tags.get("name:en")) in years and f.tags.get("landuse") == "residential" and f.shape.geom_type.endswith("Polygon")]
    return [(shape, spans) for shape, spans in found if shape.area < 2_000_000]


def buildings(rows: list[today.Outline], features: list[Feature], data_dir: Path, geography: dict) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    zones = [(year, prep(shape)) for year, shape in grown(geography["later"])]
    homes = estates(features, geography["estates"])
    airport = prep(shapely.union_all([place.area(area) for area in geography["airport"]["areas"]]))
    tree = shapely.STRtree([shape for shape, _ in homes])
    inside = {}
    for row, home in tree.query([r.middle for r in rows], predicate="within").T.tolist():
        inside.setdefault(row, home)
    out = []
    for i, (row, drawn, usual) in enumerate(zip(rows, seen.tolist(), mean.tolist(), strict=True)):
        own = dice(row.name)
        seed = int(own.integers(1, 32000))
        kind, high = beijing.looks(row, usual, own)
        zone = next((year for year, shape in zones if shape.contains(row.middle)), None)
        year = started(row.tags, own)
        if year is None and i in inside:
            # The blocks of an estate went up over a few years.
            year = int(own.choice(homes[inside[i]][1])) + int(own.integers(-1, 2))
        if year is None:
            year = _year(high, zone, drawn, own)
            if airport.contains(row.middle):
                year = max(year, geography["airport"]["years"][1] + int(own.integers(0, 10)))
        if not (row.tags.get("height") or row.tags.get("building:levels")):
            # The mean of the hectare is that of the towers around an old house.
            high = min(high, next((top for until, top in LOW if year < until), high))
        out.append(_dressed(row, year, kind, high, seed, own))
    return out


def _year(height: float, zone: int | None, drawn: int, rng: np.random.Generator) -> int:
    """The year of a building without one. `zone` is the first year in which the city had reached its ground, `drawn` one from the satellites' measurements."""
    if height < HEIGHTS[0][0] and zone == WAR and rng.random() < OLD:
        return int(rng.integers(1900, WAR))
    likely = int(rng.triangular(*next(span for top, span in HEIGHTS if height <= top)))
    if zone is None:
        # In the new towns and in the country the satellites know better.
        return max(likely, drawn) if height > HEIGHTS[0][0] else max(drawn, 1955)
    return likely


def _dressed(row: today.Outline, year: int, kind: str, height: float, seed: int, rng: np.random.Generator) -> Building:
    """The building in the look of its age."""
    if kind == "church":
        return Building(row.shape, kind, height, year, place.NOW, seed=seed)
    if year < 1946:
        old = "portland" if row.shape.area > 500 else "plastered"
        return Building(row.shape, old, height, year, place.NOW, seed=seed)
    if kind == "siheyuan":
        # Village houses since the 1970s are plain cubes of three storeys. Older ones have tiles.
        if year < 1970:
            return roofed(Building(row.shape, "siheyuan", height, year, place.NOW, seed=seed, paved=False), 0.5)
        kind = "flats"
    if kind == "council":
        kind = "dusty" if year < 1985 else "flats"
    elif kind == "glass" and year < 1980:
        kind = "slab"
    return Building(row.shape, kind, height, year, place.NOW, seed=seed)
