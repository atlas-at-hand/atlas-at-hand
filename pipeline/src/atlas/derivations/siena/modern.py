"""Today's buildings of Siena with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. The rest take one from Istat's census of 2011, which counts
the homes of each census section by the period they were built in, and puts everything before 1919 in one. Those take a
year between the time the city reached their place (drawn by hand in geography.yaml) and 1918, and inside the walls most
of them one of the 13th to the 16th century: after the plague of 1348 the city hardly grew for five hundred years. The
houses before today's stand on today's lots, as many of them as the city's fortunes let stand (`occupied`), and some of
the 12th and 13th centuries are towers, which lost their tops when the Spanish took stone from them for their citadel.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import prep

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.naples.modern import CENSUS, share
from atlas.derivations.rome.modern import Census
from atlas.importers import istat_2011

# The colony, the Lombards, the first towers, houses of brick, the year the Spanish cut the towers, the clearing of the
# old ghetto by the Campo, and flats.
COLONY, LOMBARDS, TOWERS, BRICK, CUT, CLEARED, FLATS = -28, 590, 1080, 1230, 1549, 1930, 1946
# Car parks, garages, market halls and sports halls without a year, which would otherwise take one of the old houses around them. A
# small shop is an ordinary house.
HALLS_FROM = (1930, 1990)
SHOPS, SHOP = {"retail", "commercial"}, 400
NEW = (HALLS | {"garage", "garages", "kiosk", "service", "container", "toilets"}) - {"barn", "stable", "farm_auxiliary", *SHOPS}
# After the plague some houses stood empty and fell down over the next years.
PLAGUE, FALLEN = 1348, (1349, 1375)
# About as high as a tower was left: that of its house.
CUT_TO = 20.0
# Today's lots that are larger had several houses before.
LOT = 190
# A house before today's lasted about so many years.
LASTS = (110, 340)
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 22
# Floors of each kind of ordinary house: the fewest and the most.
FLOORS = {"house": (1, 2), "domus": (1, 2), "medieval": (2, 4), "senese": (3, 5), "tuscan": (2, 3), "umbertine": (3, 4), "flats": (3, 6)}
# How often each kind has a sloping roof of tiles: nearly all of them have.
SLOPED = {"church": 1, "villa": 0.92, "house": 0.97, "domus": 0.95, "medieval": 0.96, "senese": 0.98, "tuscan": 0.97, "umbertine": 0.92, "flats": 0.7, "hall": 0.3}


def kind_of(year: int, rng: np.random.Generator, *, town: bool = True) -> str:
    """The house style of an ordinary house of a year, in the town or on a farm."""
    if year < COLONY:
        return "house"
    if year < LOMBARDS:
        return "domus" if rng.random() < 0.3 else "house"
    if year < TOWERS:
        return "house"
    if year < BRICK:
        return "medieval"
    if year < 1890:
        return "senese" if town or rng.random() < 0.6 else "tuscan"
    return "umbertine" if year < FLATS else "flats"


def looks(tags: dict[str, str], area: float, year: int, *, mean: float, town: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual.

    `mean` is the mean height of the houses of its hectare that satellites saw in 2018, or 0.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(8 + area**0.5 * 0.35, 20)
    elif use in SMALL or area < 30:
        kind, height = "hall", 3.0
    elif area > 1200 and year < 1935 and use not in HALLS:
        # Convents, hospitals and palaces, two or three high floors around their courts.
        kind, height = "senese", 4.6 * rng.integers(2, 4) + 1.0
    elif use in HALLS or (area > 2400 and use not in ("apartments", "residential", "yes")):
        kind, height = "hall", rng.uniform(6, 10)
    elif use in HOUSES or (not town and area < 140 and year > 1900 and mean < 8):
        kind, height = "villa", rng.uniform(4, 8)
    else:
        kind = kind_of(year, rng, town=town)
        low, high = FLOORS[kind] if town or year >= FLATS else (2, 2)
        height = (3.8 if kind in ("tuscan", "umbertine") else 3.4) * rng.integers(low, high + 1) + 1.0
        if area < 80 and town:
            height *= 0.8
        if mean > 0 and year > 1935:
            height = float(np.clip(mean * rng.uniform(0.75, 1.3), 5, 32))
    if levels and levels < 30:
        height = levels * (3.5 if year < 1935 else 3.1) + 1.0
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 120 and not number(tags.get("min_height")):
        height = tagged
    return kind, float(height)


def towered(house: Building, rng: np.random.Generator, chance: float) -> list[Building]:
    """A house of the time of the towers as one of them, with this chance: up to 50 metres high, and cut by the Spanish."""
    if not TOWERS <= house.start < 1310 or rng.random() >= chance:
        return [house]
    shape = house.shape
    if shape.area > 90:
        shape = min(halves(shapely.Polygon(shape.exterior), 60, 0.0, rng), key=lambda p: abs(p.area - 55), default=shape)
        shape = shapely.geometry.polygon.orient(shape) if shape.geom_type == "Polygon" and shape.area > 25 else house.shape
    height, seed = float(rng.triangular(22, 30, 50)), int(rng.integers(1, 32000))
    if house.end <= CUT:
        return [Building(shape, "tower", height, house.start, house.end, seed=seed)]
    return [Building(shape, "tower", height, house.start, CUT, seed=seed), Building(shape, "tower", float(rng.uniform(14, CUT_TO)), CUT, house.end, seed=seed)]


def before(shape: shapely.Polygon, start: int, end: int, occupied: tuple[np.ndarray, np.ndarray], rng: np.random.Generator, chance: float = 0.05) -> Iterator[Building]:
    """The houses on a lot from when the city reached it until today's building. In the lean centuries some lots stand empty."""
    lot = clean(shapely.Polygon(shape.exterior), 1.0) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.75, 0.6, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT * 1.4 else [lot]
    years, shares = occupied
    for piece in pieces:
        rank = rng.random()
        first = start + int(rng.integers(0, 8))
        while end - first >= 8:
            until = end if end - first < LASTS[1] else first + int(rng.integers(*LASTS))
            if first < PLAGUE < until and np.interp(FALLEN[1], years, shares) <= rank:
                until = int(rng.integers(*FALLEN))
            if np.interp(min((first + until) / 2, PLAGUE - 3) if first < PLAGUE else (first + until) / 2, years, shares) > rank:
                kind = kind_of(first, rng)
                low, high = FLOORS[kind]
                height = 3.3 * rng.uniform(low, high + 0.3)
                house = Building(shapely.geometry.polygon.orient(piece), kind, height, first, until, seed=int(rng.integers(1, 32000)))
                yield from towered(roofed(house, 0.38) if SLOPED.get(kind, 0.9) > rng.random() else house, rng, chance)
            first = until


def buildings(rows: list[Outline], data_dir: Path, geography: dict, census: Census, seed: int = 1348) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    lon, lat = place.to_globe(x, y)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    counted = census.years(census.find(np.array(east), np.array(north)), [r.name for r in rows])
    means = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=15)
    cleared, old = prep(place.area(geography["cleared"])), prep(place.area(geography["old"]))
    occupied = share(geography)
    out: list[Building] = []
    for row, drawn, mean in zip(rows, counted.tolist(), means.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        if tags["building"] in SHOPS and shape.area < SHOP:
            tags = {**tags, "building": "yes"}
        known = started(tags, own)
        reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        in_old = old.contains(middle)
        if known:
            year = known
        elif cleared.contains(middle):
            # The old houses here were taken down around 1930, and new blocks stand on their lots.
            year = int(own.integers(CLEARED, CLEARED + 6))
        elif drawn >= CENSUS:
            year = drawn
        elif tags["building"] in NEW or (in_old and tags["building"] in SHOPS):
            year = int(own.integers(*HALLS_FROM))
        elif in_old and own.random() < 0.9:
            # Inside the walls most houses are of the 13th to the 16th century, many with later fronts.
            first = max(reached or 1500, 1180)
            year = int(own.triangular(first, max(first + 1, 1340), max(first + 2, 1840)))
        else:
            first = max(reached or 1750, 1700)
            year = int(own.integers(first, max(first + 1, CENSUS)))
        if reached is not None:
            reached = min(reached, year)
        kind, height = looks(tags, shape.area, year, mean=mean, town=in_old, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.42 if kind == "church" else 0.36) if own.random() < SLOPED.get(kind, 0) else building)
        if kind == "hall" or shape.area < 40 or reached is None or reached >= year - 8:
            continue
        out += before(shape, reached, year, occupied, own)
    return out
