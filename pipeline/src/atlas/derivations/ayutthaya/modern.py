"""Today's buildings of Ayutthaya, with the years they were built.

Their outlines come from Overture Maps, as Bangkok's do (bangkok/modern.py), whose kinds and heights they share. The
ruins that OpenStreetMap draws as buildings are left to ruins.py. The halls of the temples take a year from their
precinct: those of `temples` in the geography, and other Buddhist temples a year by rule. The shophouses of the market
town (`old` in the geography) are of 1900 to 1975. Elsewhere hand-drawn outlines of the town in 1936 and 1958 give the
year of large houses that satellites saw by 1975, and satellites the year of the rest (city/built.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.ayutthaya.ruins import ruined
from atlas.derivations.bangkok.fabric import Spread
from atlas.derivations.bangkok.modern import FAR, HALL, LARGE, HIGH, LEAVE, SEEN_BY, SMALLEST, _lots, _not_before, looks
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import dice, number, started
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-ayutthaya-2026"
# The years of temples that the geography does not date: those of today that stand on the ground of the old city and
# its suburbs were mostly rebuilt in the 19th and 20th centuries on older ground, the rest are newer.
OLD, NEW = (1790, 1950), (1850, 1990)
# The old city and its suburbs reached this far from the middle, in metres.
SUBURBS = 4500


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    """Every building of today but the landmarks' and the ruins', on the city's plane."""
    path = raw_path(data_dir, city.lock(SOURCE_ID).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    gone = {f.id for f in features if ruined(f)}
    houses = [h for h in overture.read(path) if not h.underground]
    ids = [(h.record or "").split("@")[0] if h.dataset == "OpenStreetMap" else "" for h in houses]
    shapes = np.array(place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms)
    middles = shapely.centroid(shapes)
    away = np.hypot(shapely.get_x(middles), shapely.get_y(middles))
    least = np.full(len(shapes), float(SMALLEST))
    for far, shed in FAR:
        least[away > far] = shed
    kept = shapely.area(shapes) >= least
    # Programs drew some ruins as houses too: those on the ground of a ruin of OpenStreetMap are left out.
    ruins = [place.plane(f.shape) for f in features if f.id in gone and f.shape.geom_type.endswith("Polygon")]
    on_ruins = shapely.STRtree(ruins).query(middles, predicate="within")[0] if ruins else np.array([], int)
    kept[on_ruins] = False
    out = []
    for house, osm, shape in zip([h for h, k in zip(houses, kept) if k], [i for i, k in zip(ids, kept) if k], shapes[kept], strict=True):
        own = tags.get(osm, {})
        if osm in taken or osm in gone or own.get("building") in today.LEAVE | LEAVE or own.get("historic") in ("city_gate", "fort", "castle") or own.get("barrier") == "city_wall":
            continue
        own = {**own, "building": own.get("building", "yes")}
        if house.height:
            own.setdefault("height", str(house.height))
        if house.floors:
            own.setdefault("building:levels", str(house.floors))
        for part, piece in enumerate(place.polygons(shape)):
            middle = piece.centroid
            away = np.hypot(middle.x, middle.y)
            if piece.area < max([SMALLEST, *(shed for far, shed in FAR if away > far)]) or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985:
                continue
            for at, lot in enumerate(_lots(piece, named=bool(own.get("name")), name=f"{house.id}.{part}")):
                out.append(today.Outline(f"{osm or house.id}.{part}.{at}", own, lot, lot.centroid))
    return out


def precincts(features: list[Feature], geography: dict) -> list[tuple]:
    """The temples and palaces whose halls take a year from them: those of the geography, and every Buddhist temple of
    OpenStreetMap that is not a ruin, with a year by rule."""
    out = [(place.area(t["area"]), place.year(t["year"]), t.get("style", "wat")) for t in geography["temples"] if t.get("standing", True)]
    listed = prep(shapely.union_all([place.area(t["area"]) for t in geography["temples"]]))
    for f in features:
        if f.tags.get("amenity") != "place_of_worship" or f.tags.get("religion") != "buddhist" or not f.shape.geom_type.endswith("Polygon"):
            continue
        shape = shapely.make_valid(place.plane(f.shape))
        if shape.area < 1500 or listed.contains(shape.centroid):
            continue
        span = OLD if np.hypot(shape.centroid.x, shape.centroid.y) < SUBURBS else NEW
        out.append((shape, int(dice(f.id).integers(*span)), "wat"))
    return out


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, features: list[Feature]) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Spread(place.area(geography["old"]), geography["later"])
    old = prep(place.area(geography["old"]))
    found = precincts(features, geography)
    inside, which = shapely.STRtree([shape for shape, _, _ in found]).query(shapely.points(x, y), predicate="within")
    member = np.full(len(rows), -1)
    member[inside[::-1]] = which[::-1]
    out = []
    for row, drawn, usual, at in zip(rows, seen.tolist(), mean.tolist(), member.tolist(), strict=True):
        own = dice(row.name)
        precinct = found[at][1:] if at >= 0 else None
        if precinct and row.shape.area < 30:
            continue
        if precinct and (row.shape.area >= HALL or precinct[1] == "palace"):
            year, _ = precinct
            levels = number(row.tags.get("building:levels"))
            height = float(np.clip(number(row.tags.get("height")) or (levels or 1) * 4.5 + own.uniform(4, 8), 6, 24))
            first = started(row.tags, own) or year + int(own.integers(0, 60))
            out.append(roofed(Building(row.shape, "wat", height, first, place.NOW, seed=int(own.integers(1, 32000))), 0.95))
            continue
        in_old = old.contains(row.middle)
        kind, height = looks(row, usual, own, in_old)
        if known := started(row.tags, own):
            year = known
        elif precinct:
            year = int(own.triangular(1955, 1985, 2020))
        elif in_old and kind == "plastered":
            year = int(own.triangular(1900, 1940, 1975))
        elif (grown := later.year(row.middle, own)) and drawn <= SEEN_BY and (row.shape.area >= LARGE or height >= HIGH):
            year = grown
        else:
            year = drawn
        year = max(year, _not_before(kind, height, own))
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.42) if kind in ("plastered", "mokuzo") else building)
    return out
