"""Today's buildings of Florence with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. The rest take one from Istat's census of 2011, which counts
the homes of each census section by the period they were built in. The census puts everything before 1919 in one period,
so those take a year between the time the city reached their place (drawn by hand) and 1918. Inside the last walls most
are of the 14th to the 18th century. The Old Market was cleared from 1885, so today's houses there are of the years after
and those before them are laid out by rule (fabric.py). Elsewhere the houses before today's stand on today's lots, which in
the middle of the city keep the grid of the Roman colony. Their share of the lots that were built on follows the city's
fortunes (`occupied` in geography.yaml), and in the 12th and 13th centuries some of them are towers.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.naples.modern import CENSUS, share
from atlas.derivations.rome.modern import Census
from atlas.importers import istat_2011

# The colony, the Lombards, the town that grew again, the first towers, the year the towers were cut, the Medici, the
# clearing of the Old Market and the mines of August 1944.
COLONY, LOMBARDS, TOWN, TOWERS, CUT, DUKES, CLEARED, MINES = -40, 570, 1000, 1050, 1250, 1450, 1885, 1944
# The commune cut every tower to about this height, 50 braccia.
CUT_TO = 29.0
# Today's lots that are larger had several houses before.
LOT = 190
# A house before today's lasted about so many years, if no war took it first.
LASTS = (90, 300)
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 45
# Outside this many metres from the middle, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((3_500, 0.45, 16), (8_000, 1.3, 40), (99_000, 2.2, 60))
# Floors of each kind of ordinary house: the fewest and the most.
FLOORS = {"house": (1, 2), "domus": (1, 2), "insula": (2, 3), "medieval": (3, 4), "tuscan": (3, 4), "umbertine": (3, 4), "flats": (4, 7)}
# How often each kind has a sloping roof of tiles: nearly all of them have.
SLOPED = {"church": 1, "villa": 0.9, "house": 0.97, "domus": 0.95, "insula": 0.95, "medieval": 0.96, "tuscan": 0.97, "umbertine": 0.9, "flats": 0.6, "hall": 0.3}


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
    if year < COLONY:
        return "house"
    if year < LOMBARDS:
        throw = rng.random()
        return "domus" if throw < 0.3 else "insula" if throw < 0.45 else "house"
    if year < TOWERS:
        return "house"
    if year < DUKES:
        return "medieval"
    if year < 1885:
        return "tuscan"
    return "umbertine" if year < 1935 else "flats"


def looks(tags: dict[str, str], area: float, year: int, *, mean: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual.

    `mean` is the mean height of the houses of its hectare that satellites saw in 2018, or 0.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(8 + area**0.5 * 0.35, 22)
    elif use in SMALL or area < 30:
        kind, height = "hall", 3.0
    elif area > 1200 and year < 1935 and use not in HALLS:
        # Convents, hospitals and barracks, two or three high floors around their courts.
        kind, height = "medieval" if year < DUKES else "tuscan", 4.6 * rng.integers(2, 4) + 1.0
    elif use in HALLS or (area > 2400 and use not in ("apartments", "residential", "yes")):
        kind, height = "hall", rng.uniform(6, 11)
    elif use in HOUSES or (area < 110 and year > 1900 and mean < 8):
        kind, height = "villa", rng.uniform(4, 8)
    else:
        kind = kind_of(year, rng)
        low, high = FLOORS[kind]
        height = (3.9 if kind in ("tuscan", "umbertine") else 3.2) * rng.integers(low, high + 1) + 1.0
        if area < 90 and kind in ("medieval", "tuscan", "umbertine"):
            height *= 0.75
        if mean > 0 and year > 1935:
            height = float(np.clip(mean * rng.uniform(0.75, 1.3), 5, 45))
    if levels and levels < 40:
        height = levels * (3.7 if year < 1935 else 3.1) + 1.0
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 200 and not number(tags.get("min_height")):
        height = tagged
    if height > 45 and year > 1970:
        kind = "glass"
    return kind, float(height)


def towered(house: Building, rng: np.random.Generator, chance: float) -> list[Building]:
    """A house of the time of the towers as one of them, with this chance: up to 60 metres high, and cut in 1250."""
    if not TOWERS <= house.start < CUT or rng.random() >= chance:
        return [house]
    shape = house.shape
    if shape.area > 110:
        shape = max(halves(shapely.Polygon(shape.exterior), 75, 0.0, rng), key=lambda p: -abs(p.area - 70), default=shape)
        shape = shapely.geometry.polygon.orient(shape) if shape.geom_type == "Polygon" else house.shape
    height = float(rng.triangular(24, 36, 62))
    seed = int(rng.integers(1, 32000))
    if height <= CUT_TO or house.end <= CUT:
        return [Building(shape, "tower", height, house.start, house.end, seed=seed)]
    return [Building(shape, "tower", height, house.start, CUT, seed=seed), Building(shape, "tower", float(rng.uniform(20, CUT_TO)), CUT, house.end, seed=seed)]


def before(shape: shapely.Polygon, start: int, end: int, fires: list[int], occupied: tuple[np.ndarray, np.ndarray], rng: np.random.Generator) -> Iterator[Building]:
    """The houses on a lot from when the city reached it until today's building. A war ends them, and in the lean
    centuries some lots stand empty."""
    lot = clean(shapely.Polygon(shape.exterior), 1.0) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.75, 0.6, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT * 1.4 else [lot]
    years, shares = occupied
    for piece in pieces:
        rank = rng.random()
        first = start + int(rng.integers(0, 8))
        while end - first >= 8:
            until = end if end - first < LASTS[1] else first + int(rng.integers(*LASTS))
            for fire in fires:
                if first < fire < until:
                    until = fire
            if np.interp((first + until) / 2, years, shares) > rank:
                kind = kind_of(first, rng)
                low, high = FLOORS.get(kind, (2, 3))
                height = (3.3 if first < DUKES else 3.9) * rng.uniform(low, high + 0.5)
                house = Building(shapely.geometry.polygon.orient(piece), kind, height, first, until, seed=int(rng.integers(1, 32000)))
                yield from towered(roofed(house, 0.38) if SLOPED.get(kind, 0.9) > rng.random() else house, rng, 0.045)
            # After a war a lot stays empty for a few years.
            first = until + (int(rng.integers(3, 14)) if until in fires else 0)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, census: Census, seed: int = 1919) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    lon, lat = place.to_globe(x, y)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    counted = census.years(census.find(np.array(east), np.array(north)), [r.name for r in rows])
    means = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=30)
    cleared, mined, old = (prep(place.area(geography[name])) for name in ("cleared", "mined", "old"))
    occupied = share(geography)
    out: list[Building] = []
    for row, drawn, mean in zip(rows, counted.tolist(), means.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        in_cleared, in_old = cleared.contains(middle), old.contains(middle)
        if in_old and reached is None:
            # The last outline has a gap along the river and around the hills, and the old city has none.
            reached = 1335
        if in_cleared:
            # The houses before the clearing stood on other lots and lanes.
            reached = max(reached or 0, CLEARED)
        if known:
            year = known
        elif drawn >= CENSUS:
            year = drawn
        elif in_cleared:
            year = int(own.integers(CLEARED + 4, 1912))
        elif reached is None:
            year = int(own.integers(1750, CENSUS))
        elif in_old and shape.area < 2500 and own.random() < 0.9:
            # Inside the walls most houses are of the 14th to the 18th century.
            first = max(reached, 1280)
            year = int(own.triangular(first, max(first + 1, 1560), max(first + 2, CENSUS)))
        else:
            first = max(reached, 1700)
            year = int(own.integers(first, max(first + 1, CENSUS)))
        if in_cleared:
            year = max(year, CLEARED + 3)
        if reached is not None:
            reached = min(reached, year)
        fires = [MINES] if mined.contains(middle) and MINES < year < 1972 else []
        kind, height = looks(tags, shape.area, year, mean=mean, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.42 if kind == "church" else 0.36) if own.random() < SLOPED.get(kind, 0) else building)
        if kind == "hall" or shape.area < 40 or reached is None or reached >= year - 8:
            continue
        out += before(shape, reached, year, fires, occupied, own)
    return out
