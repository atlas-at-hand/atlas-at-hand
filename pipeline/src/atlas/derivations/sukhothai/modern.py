"""Today's buildings of Sukhothai, with the years they were built.

Their outlines come from Overture Maps, as OpenStreetMap has few houses here, and their kinds and heights follow Bangkok's rules
(bangkok/modern.py). Programs that look for houses in satellite pictures saw some in the ruins too, so the grounds of the ruined temples
are left out. Most houses take their year from the satellites (city/built.py), and large ones of the new town from hand-drawn outlines of it
(`later` in the geography). Where the market burned in 1968, nothing is older than that.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.ayutthaya.modern import precincts
from atlas.derivations.bangkok.fabric import Spread
from atlas.derivations.bangkok.modern import HALL, HIGH, LARGE, LEAVE, SEEN_BY, _lots, _not_before, looks
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import dice, number, started
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-sukhothai-2026"
# The middles of the old city and the new town. Farther than so many metres from both, outlines smaller than so many square metres are left out.
MIDDLES = ((17.0188, 99.7040), (17.0095, 99.8190))
SMALLEST, FAR = 24, ((3000, 45), (5500, 70), (8500, 90))
FIRE = 1968


def _least(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    away = np.min([np.hypot(x - mx, y - my) for mx, my in (place.spot(m) for m in MIDDLES)], axis=0)
    least = np.full(len(x), float(SMALLEST))
    for far, shed in FAR:
        least[away > far] = shed
    return least


def outlines(data_dir: Path, features: list[Feature], taken: set[str], ruined: BaseGeometry) -> list[today.Outline]:
    """Every building of today but the landmarks' and what lies in the grounds of a ruin."""
    path = raw_path(data_dir, city.lock(SOURCE_ID).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground]
    ids = [(h.record or "").split("@")[0] if h.dataset == "OpenStreetMap" else "" for h in houses]
    shapes = np.array(place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms)
    middles = shapely.centroid(shapes)
    x, y = shapely.get_x(middles), shapely.get_y(middles)
    kept = (shapely.area(shapes) >= _least(x, y)) & (np.maximum(np.abs(x), np.abs(y)) < place.HALF * 0.985)
    kept &= ~shapely.contains_xy(ruined, x, y)
    out = []
    for i in np.flatnonzero(kept).tolist():
        house, osm = houses[i], ids[i]
        own = tags.get(osm, {})
        if osm in taken or own.get("building") in today.LEAVE | LEAVE or own.get("historic"):
            continue
        own = {**own, "building": own.get("building", "yes")}
        if house.height:
            own.setdefault("height", str(house.height))
        if house.floors:
            own.setdefault("building:levels", str(house.floors))
        for part, piece in enumerate(place.polygons(shapes[i])):
            if piece.area < SMALLEST:
                continue
            for at, lot in enumerate(_lots(piece, named=bool(own.get("name")), name=f"{house.id}.{part}")):
                out.append(today.Outline(f"{osm or house.id}.{part}.{at}", own, lot, lot.centroid))
    return out


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, features: list[Feature]) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Spread(place.area(geography["old"]), geography["later"])
    old, burnt = prep(place.area(geography["old"])), prep(place.area(geography["burnt"]))
    found = precincts(features, geography)
    member = np.full(len(rows), -1)
    inside, which = shapely.STRtree([shape for shape, _, _ in found]).query(shapely.points(x, y), predicate="within")
    member[inside[::-1]] = which[::-1]
    out = []
    for row, drawn, usual, at in zip(rows, seen.tolist(), mean.tolist(), member.tolist(), strict=True):
        own = dice(row.name)
        if at >= 0 and row.shape.area < 30:
            # Kiosks and shrines of today's temples.
            continue
        if at >= 0 and row.shape.area >= HALL:
            height = float(np.clip(number(row.tags.get("height")) or (number(row.tags.get("building:levels")) or 1) * 4.5 + own.uniform(4, 7), 6, 20))
            first = started(row.tags, own) or found[at][1] + int(own.integers(0, 60))
            out.append(roofed(Building(row.shape, "wat", height, min(first, 2022), place.NOW, seed=int(own.integers(1, 32000))), 0.95))
            continue
        in_old = old.contains(row.middle)
        kind, height = looks(row, usual, own, in_old)
        if known := started(row.tags, own):
            year = known
        elif at >= 0:
            # The monks' houses.
            year = int(own.triangular(1955, 1985, 2020))
        elif in_old and kind == "plastered":
            year = int(own.triangular(1925, 1965, 1995))
        elif (grown := later.year(row.middle, own)) and drawn <= SEEN_BY and (row.shape.area >= LARGE or height >= HIGH):
            year = grown
        else:
            year = drawn
        year = max(year, _not_before(kind, height, own))
        if burnt.contains(row.middle):
            year = max(year, FIRE + 1 + int(own.integers(0, 9)))
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.42) if kind in ("plastered", "mokuzo") else building)
    return out
