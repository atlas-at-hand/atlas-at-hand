"""Today's buildings of Seoul, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Shi and others drew from satellite
pictures of East Asia. Few have a year, and only some a height. The halls of the palaces and shrines take the years of
their precincts. In the quarters of hanok that are left, a low house is a hanok of the 1920s to 1960s, or one built
again since. Elsewhere hand-drawn outlines of the growing city give the year before 1980, and satellites after it
(city/built.py). Heights are tagged ones, else the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, box_around, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-seoul-2026"
# Smaller outlines are sheds, stairs and scraps of larger ones. Larger ones without a name are whole rows of houses.
SMALLEST, LARGEST, ROW = 25, 900, 220
# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the
# files small. Far out they are mostly sheds and the low houses of villages, seen only from high up.
FAR = ((7000, 70), (10000, 120))
# Low houses in the quarters of hanok: the share that stands since before 1960, and the years of the others.
KEPT = 0.55
REBUILT = (1960, 1990, 2020)
# Lower than this, and not larger than this, a house in a quarter of hanok is one.
LOW, SMALL = 7.5, 500
# Higher than this only with steel and lifts.
TOWER = 45
# OpenStreetMap draws the gates of the palaces and of the city as buildings. The walls are drawn as lines.
LEAVE = {"wall", "gate", "city_gate"}


def outlines(data_dir: Path, features: list[Feature], taken: set[str], source_id: str = SOURCE_ID, far=FAR, sheds: list | None = None,
             part: slice = slice(None)) -> list[today.Outline]:
    """Every building of today but the landmarks', on the city's plane, from Seoul's Overture file or another city's. Those
    that `far` leaves out go to `sheds`, as they came. `part` takes some of the file, so that processes can share the work."""
    path = raw_path(data_dir, city.lock(source_id).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground][part]
    ids = [(h.record or "").split("@")[0] if h.dataset == "OpenStreetMap" else "" for h in houses]
    shapes = place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms
    out = []
    for house, osm, shape in zip(houses, ids, shapes, strict=True):
        own = tags.get(osm, {})
        if osm in taken or own.get("building") in today.LEAVE | LEAVE or own.get("historic") == "city_gate" or own.get("barrier") == "city_wall":
            continue
        own = {**own, "building": own.get("building", "yes")}
        if house.height:
            own.setdefault("height", str(house.height))
        if house.floors:
            own.setdefault("building:levels", str(house.floors))
        for part, piece in enumerate(place.polygons(shape)):
            middle = piece.centroid
            away = np.hypot(middle.x, middle.y)
            if max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985:
                continue
            if piece.area < max([SMALLEST, *(least for beyond, least in far if away > beyond)]):
                if sheds is not None:
                    sheds.append(today.Outline(house.id, own, piece, middle))
                continue
            for at, lot in enumerate(_lots(piece, named=bool(own.get("name")), name=f"{house.id}.{part}")):
                out.append(today.Outline(f"{osm or house.id}.{part}.{at}", own, lot, lot.centroid))
    return out


def _lots(shape: shapely.Polygon, *, named: bool, name: str) -> list[shapely.Polygon]:
    """The outline with few corners, or several houses where it is as large as a row of them."""
    if shape.area > LARGEST and not named:
        box = box_around(shape)
        deep = min(np.hypot(*(box[1] - box[0])), np.hypot(*(box[2] - box[1])))
        # A wide one is a hall or a block of flats.
        if deep < 26:
            return [lot for piece in halves(shape, ROW, 0.0, dice(name)) if (lot := clean(piece, 0.8)) is not None and lot.area > SMALLEST]
    outline = clean(shape, 0.8)
    return [] if outline is None else [outline]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1953) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=30)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    hanok = prep(shapely.union_all([place.area(h["area"]) for h in geography["hanok"]]))
    halls = [(prep(place.area(h["area"])), place.year(h["year"]), [tuple(place.year(y) for y in gone) for gone in h.get("gone", [])]) for h in geography["halls"]]
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        hall = next(((year, gone) for area, year, gone in halls if area.contains(row.middle)), None)
        if hall and row.shape.area < 60:
            # Kiosks and toilets of today's palaces.
            continue
        if hall:
            year, gone = hall
            height = float(np.clip(number(row.tags.get("height")) or (number(row.tags.get("building:levels")) or 1) * 4 + own.uniform(3, 6), 5, 20))
            first, seed_ = started(row.tags, own) or year, int(own.integers(1, 32000))
            # A precinct whose halls burned or were taken down, and were built again: the same halls before and after.
            spans, start = [], first
            for lost, back in gone:
                if start < lost:
                    spans.append((start, lost))
                start = max(start, back)
            spans.append((start, place.NOW))
            out += [roofed(Building(row.shape, "siheyuan", height, a, b, seed=seed_), 0.55) for a, b in spans]
            continue
        in_old = old.contains(row.middle)
        kind, height = looks(row, usual, own, hanok.contains(row.middle))
        if known := started(row.tags, own):
            year = known
        elif kind == "siheyuan":
            year = int(own.triangular(1925, 1935, 1960)) if own.random() < KEPT else int(own.triangular(*REBUILT))
        elif in_old:
            # What is not a hanok in the old city came after the war, most of it after 1970.
            year = int(own.triangular(1953, 1985, 2018))
        else:
            year = later.year(row.middle) or drawn
        # Seoul was built again since the 1970s: blocks of flats and towers stand where the city reached long before.
        year = max(year, _not_before(kind, height, own))
        if kind == "panel" and year < 1962:
            kind = "council"
        if kind in ("glass", "slab") and year < 1965:
            kind = "council"
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.5) if kind == "siheyuan" else building)
    return out


def _not_before(kind: str, height: float, rng: np.random.Generator) -> int:
    """The earliest likely year of a building of this kind and height. Few towers or blocks of flats are older than the 1970s."""
    if height > 90:
        return int(rng.triangular(1995, 2010, 2024))
    if kind in ("glass", "slab") and height > TOWER:
        return int(rng.triangular(1978, 2000, 2024))
    if kind == "panel":
        return int(rng.triangular(1971, 1992, 2022))
    if kind == "redbrick":
        return int(rng.triangular(1978, 1993, 2020))
    return 0


def looks(row: today.Outline, usual: float, rng: np.random.Generator, hanok: bool) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 9) * rng.uniform(0.75, 1.4) / 3), 1, 30)) * 3 + 0.6
    if levels and levels < 130:
        height = levels * 3.0 + 0.8
    if tagged and 2 < tagged < 600:
        height = tagged
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 22)
    if hanok and area < SMALL and height < LOW and not (levels and levels > 1):
        return "siheyuan", rng.uniform(3.8, 5.0)
    if use in HALLS or (area > 3000 and height < 25):
        return "hall", min(height, rng.uniform(8, 16))
    if use in HOUSES:
        return "villa", min(height, 10)
    if use == "apartments" or (height > 30 and area > 600 and use in ("residential", "yes") and rng.random() < 0.8):
        # Blocks of flats in long slabs, most of them white.
        return ("panel" if height > 20 else "council"), height
    if height > TOWER:
        return ("glass" if rng.random() < 0.5 else "slab"), height
    if height < 8 and area < 220 and rng.random() < 0.6:
        # Houses of one or two floors for one family, of the 1960s to 1980s.
        return "jutaku", height
    if height < 17 and area < 400:
        # Houses of three to five floors for several families, most of red brick.
        return ("redbrick" if rng.random() < 0.65 else "flats"), height
    return ("flats" if rng.random() < 0.55 else "slab"), height
