"""Today's buildings of Genoa with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. The rest take one from Istat's census of 2011, which counts
the homes of each census section by the period they were built in, and puts everything before 1919 in one. Those take a
year between the time the city reached their place (drawn by hand in geography.yaml) and 1918, and in the old town most of
them one of the 13th to the 18th century. Whole quarters were torn down and built anew between 1890 and 1980: today's
houses there take the years of the works (`rebuilt`), and what stood there is laid out by rule (fabric.py). Elsewhere the
houses before today's stand on today's lots from the year the city reached a place, as many of them as the city's
fortunes let stand (`occupied`). Some of the 12th and 13th centuries are towers, which an edict cut down in 1196. The French
bombs of 1684 and the British ones of 1942 end a share of the houses they reached (`fires`).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import PreparedGeometry, prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.naples.modern import CENSUS, share
from atlas.derivations.rome.modern import Census
from atlas.importers import istat_2011

# Rome's peace, the end of the empire in the west, the walls of the commune, plastered and painted fronts, the first blocks of the 19th
# century's new streets, and flats.
ROMAN, WEST, COMMUNE, PAINTED, BLOCKS, FLATS = -201, 476, 1130, 1530, 1868, 1946
# The towers of the families, the edict that cut all but one to 80 palms, about 20 metres, and the years over which half of what was
# left of them became plain houses.
TOWERS, CUT, CUT_TO, GONE = (1105, 1240), 1196, 20.0, (1260, 1560)
# Today's lots that are larger had several houses before.
LOT = 210
# A house before today's lasted about so many years, if no war took it first.
LASTS = (120, 340)
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 35
# Outside this many metres from the middle, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((3_600, 0.45, 16), (7_500, 1.3, 40), (99_000, 2.0, 60))
# Floors of each kind of ordinary house in the city: the fewest and the most. Genoa built high early, for want of flat land.
FLOORS = {"house": (1, 2), "domus": (1, 2), "genoese_stone": (3, 6), "genoese": (5, 7), "umbertine": (5, 7), "flats": (5, 9), "polykatoikia": (6, 11)}
# How often each kind has a sloping roof: slate on the old houses, terraces on the flats.
SLOPED = {"church": 1, "villa": 0.8, "house": 0.95, "domus": 0.95, "genoese_stone": 0.95, "genoese": 0.9, "umbertine": 0.45, "flats": 0.25, "polykatoikia": 0.05, "hall": 0.2}


def outlines(features, taken: set[str]) -> list[Outline]:
    """Today's buildings of OpenStreetMap, simpler the farther they are from the middle."""
    out = []
    for row in today.outlines(features, taken):
        far = max(abs(row.middle.x), abs(row.middle.y))
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def kind_of(year: int, rng: np.random.Generator) -> str:
    """The house style of an ordinary house of a year."""
    if year < ROMAN:
        return "house"
    if year < WEST:
        return "domus" if rng.random() < 0.3 else "house"
    if year < COMMUNE:
        return "house"
    if year < PAINTED:
        return "genoese_stone"
    if year < BLOCKS:
        return "genoese"
    if year < FLATS:
        return "umbertine"
    return "flats" if year < 1964 else "polykatoikia"


# A house of the old town of more square metres than this is a block that took the place of several, or a palace.
WHOLE = 1100
# Tanks for oil and grain. Without a year of their own they come from the time when the port first had them, an estimate.
TANKS = {"storage_tank", "silo", "gasometer"}


def looks(tags: dict[str, str], area: float, year: int, *, mean: float, town: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual.

    `mean` is the mean height of the houses of its hectare that satellites saw in 2018, or 0.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(9 + area**0.5 * 0.38, 24)
    elif use in SMALL or area < 30:
        kind, height = "hall", 3.0
    elif use in HALLS or tags.get("man_made") in TANKS or (area > 2800 and use not in ("apartments", "residential", "yes")):
        kind, height = "hall", rng.uniform(7, 13)
    elif use in HOUSES or (not town and area < 130 and mean < 8):
        kind, height = "villa" if year > 1880 else "genoese", rng.uniform(5, 9)
    else:
        kind = kind_of(year, rng)
        low, high = FLOORS[kind] if town or year >= BLOCKS else (2, 4)
        height = (3.7 if kind in ("genoese", "umbertine") else 3.1) * rng.integers(low, high + 1) + 1.0
        if area < 110 and town:
            height *= 0.85
        if mean > 0 and year > 1919:
            height = float(np.clip(mean * rng.uniform(0.75, 1.35), 6, 55))
    if levels and levels < 45:
        height = levels * (3.6 if year < 1935 else 3.1) + 1.0
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 200 and not number(tags.get("min_height")):
        height = tagged
    if height > 48 and year > 1970:
        kind = "glass"
    return kind, float(height)


@dataclass
class Fire:
    """Bombs that ended a share of the houses in an area."""

    year: int
    area: PreparedGeometry
    share: float


def fires(entries: list[dict]) -> list[Fire]:
    return [Fire(place.year(e["year"]), prep(place.area(e["area"])), e["share"]) for e in entries]


def towered(house: Building, rng: np.random.Generator, chance: float) -> list[Building]:
    """A house of the 12th or early 13th century as the tower of a family, with this chance. The edict of 1196 cuts it down, and later it is a plain house."""
    if not TOWERS[0] <= house.start < TOWERS[1] or rng.random() >= chance:
        return [house]
    shape = house.shape
    if shape.area > 80:
        shape = min(halves(shapely.Polygon(shape.exterior), 50, 0.0, rng), key=lambda p: abs(p.area - 45), default=shape)
        shape = shapely.geometry.polygon.orient(shape) if shape.geom_type == "Polygon" and shape.area > 20 else house.shape
    height, seed, gone = float(rng.triangular(22, 28, 40)), int(rng.integers(1, 32000)), int(rng.integers(*GONE))
    out = []
    for kind, top, start, end in (("tower", height, house.start, CUT), ("tower", CUT_TO - float(rng.uniform(0, 2)), max(house.start, CUT), gone), ("genoese_stone", float(rng.uniform(14, 18)), gone, house.end)):
        if (until := min(end, house.end)) > start:
            out.append(Building(shape, kind, top, start, until, seed=seed))
    return out


def before(shape: shapely.Polygon, start: int, end: int, hit: list[int], occupied: tuple[np.ndarray, np.ndarray], rng: np.random.Generator, *, town: bool = True, chance: float = 0.07) -> Iterator[Building]:
    """The houses on a lot from when the city reached it until today's building. Bombs end them in the years `hit`, and in
    the lean centuries some lots stand empty."""
    lot = clean(shapely.Polygon(shape.exterior), 1.0) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.75, 0.6, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT * 1.4 else [lot]
    years, shares = occupied
    for piece in pieces:
        rank = rng.random()
        first = start + int(rng.integers(0, 8))
        while end - first >= 8:
            until = end if end - first < LASTS[1] else first + int(rng.integers(*LASTS))
            for year in hit:
                if first < year < until:
                    until = year
            if np.interp((first + until) / 2, years, shares) > rank:
                kind = kind_of(first, rng)
                low, high = FLOORS[kind] if town else (2, 3)
                # The houses of the 12th century were lower than those of the 15th.
                grown = 0.65 + 0.35 * float(np.clip((first - 1100) / 300, 0, 1)) if kind == "genoese_stone" else 1.0
                height = 3.4 * grown * rng.uniform(low, high + 0.4)
                house = Building(shapely.geometry.polygon.orient(piece), kind, height, first, until, seed=int(rng.integers(1, 32000)))
                yield from towered(roofed(house, 0.38) if SLOPED.get(kind, 0.9) > rng.random() else house, rng, chance if town else 0)
            # After the bombs a lot stays empty for a few years.
            first = until + (int(rng.integers(2, 14)) if until in hit else 0)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, shores: Shores, census: Census, seed: int = 1339) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    lon, lat = place.to_globe(x, y)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    counted = census.years(census.find(np.array(east), np.array(north)), [r.name for r in rows])
    means = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=40)
    old, bombs = prep(place.area(geography["old"])), fires(geography["fires"])
    rebuilt = [(place.year(e["from"]), place.year(e["to"]), prep(place.area(e["area"]))) for e in geography["rebuilt"]]
    occupied = share(geography)
    out: list[Building] = []
    for row, drawn, mean in zip(rows, counted.tolist(), means.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        if won := shores.land_since(middle):
            reached = max(reached, won) if reached is not None else None
            drawn = max(drawn, won + int(own.integers(1, 10)))
        in_old = old.contains(middle)
        works = next(((a, b) for a, b, area in rebuilt if area.contains(middle)), None)
        if works and reached is not None:
            # The houses before the works stood on other lots and streets.
            reached = max(reached, works[0])
        if known:
            year = known
        elif works:
            year = drawn if drawn > works[1] else int(own.integers(works[0], works[1] + 1))
        elif drawn >= CENSUS:
            year = drawn
        elif reached is None:
            year = int(own.integers(1780, CENSUS))
        elif in_old and own.random() < 0.9:
            # The old town keeps most of its houses, medieval ones under later fronts and floors. Its few whole blocks are later.
            first = max(reached, 1200 if shape.area < WHOLE else 1780)
            year = int(own.triangular(first, max(first + 1, 1590), max(first + 2, 1860)))
        else:
            first = max(reached, 1700)
            year = int(own.integers(first, max(first + 1, CENSUS)))
        if tags.get("man_made") in TANKS and not known:
            year = max(year, int(own.integers(1925, 1970)))
        if won and year <= won:
            # A start_date of a century can fall before the ground was won from the sea.
            year = won + int(own.integers(1, 10))
        hit = []
        for fire in bombs:
            if fire.area.contains(middle) and own.random() < fire.share:
                if in_old and not known and year < fire.year:
                    # Today's house took the place of one that burned.
                    year = fire.year + int(own.integers(3, 25))
                if year > fire.year:
                    hit.append(fire.year)
        if reached is not None:
            reached = min(reached, year)
        kind, height = looks(tags, shape.area, year, mean=mean, town=in_old or year >= BLOCKS, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.42 if kind == "church" else 0.36) if own.random() < SLOPED.get(kind, 0) else building)
        if kind == "hall" or shape.area < 40 or reached is None or reached >= year - 8:
            continue
        out += before(shape, reached, year, hit, occupied, own, town=in_old)
    return out
