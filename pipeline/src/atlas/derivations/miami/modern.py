"""Today's buildings of Miami and its neighbours, with the years they were built.

Outlines, heights, uses and years are Miami-Dade County's (importers/miami_dade_buildings.py): its map of building
outlines, measured from the air, and the year of the main building on each parcel in the property appraiser's roll.
Nine in ten have a year. A building without one takes the year the city reached its street block, or else one from
satellites (city/built.py). Outbuildings, and further out the corners that do not show, are left out, which keeps the
city's files small.

The county draws whole city blocks as one outline with the height of the tallest tower on it. `sharpened` takes such a
block apart into OpenStreetMap's buildings, or else gives it one estimated tower on a low base.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.today import dice, number
from atlas.derivations.mexico_city.work import spread
from atlas.derivations.moscow.waters import Dry
from atlas.importers.miami_dade_buildings import Row

# Metres from the middle, the tolerance of the outline in metres, and the smallest building in square metres.
DETAIL = ((place.INNER, 0.45, 28), (6_000, 0.6, 45), (9_000, 0.9, 55), (99_000, 1.2, 65))
# Below this many square metres, a house beyond the finer ground that is nearly a box is drawn as one.
BOXED = 450
# The roll gives no years before the city that can be trusted: a few are slips of the pen.
TRUSTED = 1897
# Nor are large buildings, of more square metres than the first, older than the second.
LARGE = (1_100, 1912)
# The earliest year for a building of unknown year, or whose parcel's year is an older house's, taller than so many metres.
EARLIEST = ((75, 1965), (48, 1950), (22, 1920))
# Parts of the names of uses, for churches, for halls and for single houses.
CHURCH, HALL = ("RELIGIOUS",), ("WAREHOUSE", "MANUFACTURING", "INDUSTRIAL", "MINERAL", "HEAVY IND", "AUTOMOTIVE", "SHOPPING CENTER", "AIRPORT", "UTILITY", "SERVICE STATION")
SINGLE = ("SINGLE FAMILY", "2 LIVING UNITS", "MOBILE HOME", "TOWNHOUSE")
MOBILE = "MOBILE HOME PARK : MOBILE"
# Private ground without a building on the roll.
VACANT = ("VACANT LAND - COMMERCIAL", "VACANT RESIDENTIAL")


# An outline of more square metres than the first is a block of several buildings, and one of more than the second and
# higher than the third is a tower on a base that covers its whole parcel.
BLOCK, BASED, TOWER = 2_600, 1_900, 32.0
# Square metres of an estimated tower.
SLENDER = 1_300


@dataclass(frozen=True)
class Outline:
    row: Row
    name: str
    shape: shapely.Polygon
    middle: shapely.Point


def outlines(rows: list[Row], wet: shapely.Geometry) -> list[Outline]:
    """The buildings in the city's square, cleaned in many processes at once, without those that stand in the water."""
    shapely.prepare(wet)
    size = -(-len(rows) // 96)
    return [o for part in spread(lambda i: _cleaned(rows[i * size:(i + 1) * size], wet), 96) for o in part]


def _gone(row: Row) -> bool:
    """Whether the outline is of a building that was taken down, such as the Mandarin Oriental in 2026: the roll calls its
    ground vacant, and the county gives it no year, height or floors."""
    return row.use.startswith(VACANT) and not (row.year or row.height or row.floors)


def _cleaned(rows: list[Row], wet: shapely.Geometry) -> list[Outline]:
    out = []
    for row in rows:
        if _gone(row):
            continue
        for part, shape in enumerate(place.polygons(place.plane(row.shape))):
            middle = shape.centroid
            far = max(abs(middle.x), abs(middle.y))
            if far > place.HALF * 0.985 or wet.contains(middle):
                continue
            tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
            if shape.area < smallest:
                continue
            outline = clean(shape, tolerance)
            if outline is not None and far > place.INNER and outline.area < BOXED and not outline.interiors:
                box = outline.minimum_rotated_rectangle
                if outline.area > 0.78 * box.area:
                    outline = shapely.geometry.polygon.orient(box)
            if outline is not None and outline.area >= smallest * 0.8:
                out.append(Outline(row, f"{row.id}.{part}", outline, middle))
    return out


def sharpened(found: list[Outline], features: list) -> list[Outline]:
    """The outlines with the large ones downtown and along the beach taken apart, each part with the county's use and year."""
    known = []
    for f in features:
        part = "building:part" in f.tags
        if not (part or "building" in f.tags) or f.tags.get("building") == "roof" or not f.shape.geom_type.endswith("Polygon"):
            continue
        levels, tagged = number(f.tags.get("building:levels")), number(f.tags.get("height"))
        high = tagged if tagged and 2 < tagged < 330 else levels * 3.3 + 1 if levels and levels < 100 else 0.0
        for shape in place.polygons(place.plane(f.shape)):
            shape = clean(shape, 0.6)
            if shape is not None and shape.area > 150 and (high or not part):
                known.append((f.id, shape, high, part))
    tree = shapely.STRtree([shape.centroid for _, shape, _, _ in known])
    out = []
    for o in found:
        high = tall(o.row)
        if not (o.shape.area > BLOCK or (o.shape.area > BASED and high > TOWER)):
            out.append(o)
            continue
        inside = [known[i] for i in tree.query(o.shape.buffer(4), predicate="contains").tolist()]
        whole = [k for k in inside if not k[3]]
        towers = [k for k in inside if k[2] > TOWER and k[1].area < 0.8 * o.shape.area]
        if len(whole) > 1 and sum(shape.area for _, shape, _, _ in whole) > 0.55 * o.shape.area and not any(k[3] for k in towers):
            # Several buildings share the outline. The county's height is the tallest one's.
            own = dice(o.name)
            highest = max(whole, key=lambda k: (k[2], k[1].area))
            for name, shape, tagged, _ in whole:
                height = tagged or (high if name == highest[0] and high < 60 else min(high or 9.0, float(own.uniform(5, 18))))
                out.append(_part(o, name, shape, height))
        elif towers:
            base = min([k[2] for k in inside if k[3] and 4 < k[2] <= TOWER] or [min(high or 99.0, 14.0 + o.shape.area % 9)])
            out.append(_part(o, "base", o.shape, base))
            out += [_part(o, name, shape, height) for name, shape, height, _ in towers]
        elif high > TOWER and o.shape.area > BASED:
            # The tower stands somewhere on this base: its place and shape are guesses.
            share = (SLENDER / o.shape.area) ** 0.5
            tower = shapely.affinity.scale(o.shape.minimum_rotated_rectangle, share, share).intersection(o.shape)
            out.append(_part(o, "base", o.shape, 12.0 + o.shape.area % 9))
            out += [_part(o, "tower", clean(p, 0.6), high) for p in place.polygons(tower) if p.area > 300 and clean(p, 0.6) is not None]
        else:
            out.append(o)
    return out


def _part(o: Outline, name: str, shape: shapely.Polygon, height: float) -> Outline:
    return Outline(replace(o.row, height=height, floors=0), f"{o.name}.{name}", shape, shape.centroid)


def years(found: list[Outline]) -> np.ndarray:
    """The roll's year of each building, or 0 where it has none that can be true."""
    out = np.zeros(len(found), int)
    for i, o in enumerate(found):
        year = o.row.year
        if TRUSTED <= year <= 2026 and year >= next((y for h, y in EARLIEST if tall(o.row) > h), 0) and not (o.shape.area > LARGE[0] and year < LARGE[1]):
            out[i] = year
    return out


def tall(row: Row) -> float:
    """The height the county measured, or that of the floors, or 0."""
    if 2 < row.height < 330:
        return row.height
    return row.floors * 3.2 + 1 if 0 < row.floors < 90 else 0.0


def buildings(found: list[Outline], known: np.ndarray, reached: np.ndarray, data_dir: Path, zones: dict, dry: Dry) -> list[Building]:
    x, y = np.array([[o.middle.x, o.middle.y] for o in found]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(o.name).random() for o in found]))
    mean = built.heights(data_dir, x, y)
    size = -(-len(found) // 96)

    def part(n: int) -> list[Building]:
        span = range(n * size, min((n + 1) * size, len(found)))
        return [_building(found[i], int(known[i]), int(reached[i]), int(seen[i]), float(mean[i]), zones, dry) for i in span]

    return [b for made in spread(part, 96) for b in made]


def _building(o: Outline, known: int, reached: int, seen: int, usual: float, zones: dict, dry: Dry) -> Building:
    own = dice(o.name)
    height = tall(o.row) or float(np.clip((usual or 5) * own.uniform(0.8, 1.2), 3.5, 25))
    year = known
    if not year:
        year = seen
        if reached:
            late = reached + 25 < 2020 and own.random() >= 0.6
            year = int(own.integers(reached + 25, 2022)) if late else reached + int(own.integers(0, 25))
            if seen >= 1980 and (height > 12 or o.shape.area > 600):
                year = max(year, seen)
        year = max(year, next((y for h, y in EARLIEST if height > h), 0) + int(own.integers(0, 10)))
        if o.shape.area > LARGE[0]:
            year = max(year, LARGE[1] + int(own.integers(0, 12)))
        year = min(year, 2024)
    # Nothing stood on the made islands before they were land.
    if won := dry.since(o.middle):
        year = max(year, won + 1)
    beach, core = zones["beach"].contains(o.middle), zones["core"].contains(o.middle)
    kind, pitch = looks(o.row.use, year, height, o.shape.area, beach, core, own)
    building = Building(o.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
    if pitch and o.shape.area < 2500:
        building = roofed(building, pitch)
        # The county measured houses to the ridge.
        building.height = max(building.height - building.rise * 0.9, 2.7)
    return building


def looks(use: str, year: int, height: float, area: float, beach: bool, core: bool, rng: np.random.Generator) -> tuple[str, float]:
    """The style of a building of its time, and the pitch of its roof or 0 for a flat one."""
    if any(word in use for word in CHURCH) and height < 30 and area > 150:
        return "church", 0.7
    if MOBILE in use:
        return "jutaku", 0.2
    if any(word in use for word in HALL) and height < 20 or area > 3500 and height < 13:
        return "hall", 0.0
    if height > 28:
        if year < 1942:
            return "portland", 0.0
        if year < 1978:
            # White slabs of flats and hotels along the beach and Brickell Avenue.
            return "slab", 0.0
        return ("glass" if core or rng.random() < 0.55 else "slab"), 0.0
    if height < 9.5 and area < 700 and (not use or any(word in use for word in SINGLE) or area < 260):
        if year < 1921:
            # Frame houses and bungalows of Dade County pine.
            return "wooden", 0.55
        if year < 1931:
            # Mediterranean Revival of the boom, and many plain bungalows beside it.
            return ("whitewashed" if beach or rng.random() < 0.6 else "wooden"), 0.45
        if year < 1946:
            return "whitewashed", 0.4 if rng.random() < 0.7 else 0.0
        if year < 1975:
            # Houses of concrete blocks, painted, under low roofs of white or red tiles or gravel.
            return ("whitewashed" if rng.random() < 0.55 else "jutaku"), 0.28 if rng.random() < 0.8 else 0.0
        return "whitewashed", 0.4 if rng.random() < 0.85 else 0.0
    if year < 1930:
        if core:
            return ("portland" if rng.random() < 0.5 else "plastered"), 0.0
        return ("whitewashed" if beach or rng.random() < 0.5 else "plastered"), 0.35 if rng.random() < 0.4 else 0.0
    if year < 1956:
        # Art Deco and its successors: hotels, flats and shops with flat roofs in white and pastel colours.
        return ("painted" if beach or rng.random() < 0.5 else "plastered"), 0.0
    if year < 1985:
        return ("flats" if rng.random() < 0.6 else "painted"), 0.0
    return ("flats" if rng.random() < 0.7 or height < 14 else "glass"), 0.0
