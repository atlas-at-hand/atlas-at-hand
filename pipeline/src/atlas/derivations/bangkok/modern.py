"""Today's buildings of Bangkok, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Google and Microsoft found with
programs in satellite pictures. Few have a year, and few a height. The halls of the temples take a year from their
temple's precinct (`temples` in the geography), and those of the palaces from the palace's. Elsewhere hand-drawn
outlines of the city in 1936 and 1958 give the year of houses that satellites saw by 1975, and satellites the year of
the rest (city/built.py). Heights are tagged ones, else the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.bangkok import waters
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import box_around, halves, outlines as grown_by
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-bangkok-2026"
# Smaller outlines are sheds, stairs and scraps of larger ones. Larger ones without a name are whole rows of shophouses.
SMALLEST, LARGEST, ROW = 22, 700, 180
# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the
# files small. Far out they are mostly sheds and the low houses of villages, seen only from high up.
FAR = ((5000, 50), (8000, 90), (10500, 140))
# Higher than this only with steel and lifts.
TOWER = 45
# Houses that satellites saw by this year take their year from the outlines of the growing city, if one holds them.
SEEN_BY = 1975
# Metres from the outline before at which a place inside the next outline is reached last.
SPREAD = 3000
# OpenStreetMap draws the gates and walls of the palaces and temples as buildings too.
LEAVE = {"wall", "gate", "city_gate"}
# The halls of a temple are of brick and plaster under steep roofs. Smaller buildings in its grounds are the monks' houses.
HALL = 120
# The years of temples that the geography does not date: west of the river, inside the moats of 1851, and farther out.
WEST, OLD, NEW = (1600, 1780), (1782, 1860), (1820, 1960)


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    """Every building of today but the landmarks', on the city's plane."""
    path = raw_path(data_dir, city.lock(SOURCE_ID).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground]
    ids = [(h.record or "").split("@")[0] if h.dataset == "OpenStreetMap" else "" for h in houses]
    shapes = np.array(place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms)
    # Most outlines far out are too small to keep. Leaving them out before they are cleaned saves a minute.
    middles = shapely.centroid(shapes)
    away = np.hypot(shapely.get_x(middles), shapely.get_y(middles))
    least = np.full(len(shapes), float(SMALLEST))
    for far, shed in FAR:
        least[away > far] = shed
    kept = shapely.area(shapes) >= least
    out = []
    for house, osm, shape in zip([h for h, k in zip(houses, kept) if k], [i for i, k in zip(ids, kept) if k], shapes[kept], strict=True):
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
            if piece.area < max([SMALLEST, *(shed for far, shed in FAR if away > far)]) or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985:
                continue
            for at, lot in enumerate(_lots(piece, named=bool(own.get("name")), name=f"{house.id}.{part}")):
                out.append(today.Outline(f"{osm or house.id}.{part}.{at}", own, lot, lot.centroid))
    return out


def _lots(shape: shapely.Polygon, *, named: bool, name: str) -> list[shapely.Polygon]:
    """The outline with few corners, or several houses where it is as large as a row of them."""
    if shape.area > LARGEST and not named:
        box = box_around(shape)
        deep = min(np.hypot(*(box[1] - box[0])), np.hypot(*(box[2] - box[1])))
        # A wide one is a hall, a market or a block of flats.
        if deep < 24:
            return [lot for piece in halves(shape, ROW, 0.0, dice(name)) if (lot := clean(piece, 0.8)) is not None and lot.area > SMALLEST]
    outline = clean(shape, 0.8)
    return [] if outline is None else [outline]


def precincts(features: list[Feature], geography: dict) -> list[tuple]:
    """The temples and palaces whose halls take a year from them: those of the geography, and every Buddhist temple of
    OpenStreetMap with a year by rule. West of the river, where most temples are of the Ayutthaya years, it lies between
    `WEST`; inside the moats of 1851, between `OLD`; and farther out, between `NEW`."""
    out = [(place.area(t["area"]), place.year(t["year"]), t.get("style", "wat")) for t in geography["temples"]]
    west = prep(waters.west_bank(features))
    old = prep(place.area(geography["old"]))
    listed = prep(shapely.union_all([shape for shape, _, _ in out]))
    for f in features:
        if f.tags.get("amenity") != "place_of_worship" or f.tags.get("religion") != "buddhist" or not f.shape.geom_type.endswith("Polygon"):
            continue
        shape = shapely.make_valid(place.plane(f.shape))
        if shape.area < 1500 or listed.contains(shape.centroid):
            continue
        own = dice(f.id)
        span = WEST if west.contains(shape.centroid) else OLD if old.contains(shape.centroid) else NEW
        out.append((shape, int(own.integers(*span)), "wat"))
    return out


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, features: list[Feature], seed: int = 1782) -> list[Building]:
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
            # Kiosks, toilets and shrines of today's temples.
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
            # The monks' houses: wooden ones on posts before, of concrete since.
            year = int(own.triangular(1955, 1985, 2020))
        elif in_old and kind == "plastered":
            # Shophouses of brick and plaster of the old city, most of them of 1900 to 1960.
            year = int(own.triangular(1890, 1935, 1975))
        elif (grown := later.year(row.middle, own)) and drawn <= SEEN_BY:
            year = grown
        else:
            year = drawn
        year = max(year, _not_before(kind, height, own))
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.42) if kind in ("plastered", "mokuzo") else building)
    return out


class Spread:
    """When the city reached a place inside its outline of a year: the farther from the outline before, the later, give
    or take a tenth of the time between them, so that the city spreads outwards instead of filling the fields evenly.
    The first outline spreads from the old city, from 30 years before it."""

    def __init__(self, old: shapely.Polygon, entries: list[dict]):
        steps = grown_by(entries)
        self.steps = [(year, prep(shape), before) for (year, shape), before in zip(steps, [old, *(shape for _, shape in steps[:-1])], strict=True)]
        self.first = steps[0][0] - 30

    def year(self, at: shapely.Point, rng: np.random.Generator) -> int | None:
        last = self.first
        for year, shape, before in self.steps:
            if shape.contains(at):
                share = np.clip(before.distance(at) / SPREAD + rng.normal(0, 0.1), 0, 1)
                return int(last + (year - last) * share)
            last = year
        return None


def _not_before(kind: str, height: float, rng: np.random.Generator) -> int:
    """The earliest likely year of a building of this kind and height. Few towers are older than the 1970s."""
    if height > 150:
        return int(rng.triangular(1995, 2010, 2024))
    if kind in ("glass", "slab") and height > TOWER:
        return int(rng.triangular(1976, 1995, 2024))
    if kind == "polykatoikia":
        return int(rng.triangular(1980, 2000, 2022))
    if kind == "flats":
        return int(rng.triangular(1955, 1975, 2015))
    return 0


def looks(row: today.Outline, usual: float, rng: np.random.Generator, old: bool) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.7, 1.35) / 3.2), 1, 30)) * 3.2 + 0.6
    if levels and levels < 130:
        height = levels * 3.2 + 1.0
    if tagged and 2 < tagged < 600:
        height = tagged
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 22)
    if use in HALLS or (area > 2500 and height < 25):
        return "hall", min(height, rng.uniform(8, 16))
    if height > TOWER:
        return ("glass" if rng.random() < 0.55 else "slab"), height
    if height > 22 and area > 500:
        # Blocks of flats with balconies, most of them white or cream.
        return "polykatoikia", height
    if old and height < 16 and area < 500:
        # Shophouses of two or three floors in the old city, plastered over brick.
        return "plastered", min(height, rng.uniform(7, 12))
    if use in HOUSES or (height < 8 and area < 200):
        # Houses of one or two floors, of concrete or of wood on posts.
        return ("mokuzo" if rng.random() < 0.3 else "jutaku"), min(height, rng.uniform(4.5, 7.5))
    if height < 20 and area < 600:
        # Rows of shophouses of three to five floors, of concrete.
        return "flats", height
    return ("slab" if rng.random() < 0.5 else "flats"), height
