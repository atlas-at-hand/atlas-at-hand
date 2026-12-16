"""Today's buildings of Paris and the towns around it, with the year, height and roof that the city's planners give each (Apur).

Four in five have a year, though many of those are round ones. Most others have the period they are from, and a year
inside it is drawn by chance. The rest take the year of the nearest building that has one.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, mansard, roofed
from atlas.derivations.city.today import CHURCHES, dice
from atlas.importers import apur_buildings
from atlas.importers.osm import Feature

# "1800" and "1850" on the last day of a period say no more than the period does.
VAGUE = {(1, 1800), (2, 1850)}
# The oldest houses of the first period that stand are from the 17th and 18th centuries, but for a few.
OLDEST, USUAL = 1610, 1740
# Sheds and garages outside the city are left out: square metres, and metres of height.
SMALLEST, LOWEST = 60, 2.8
TOWER = 46


@dataclass
class House:
    name: str
    shape: shapely.Polygon
    middle: shapely.Point
    height: float
    start: int
    slab: bool
    roof: str
    inner: bool


def drawn(year: int | None, period: int, rng: np.random.Generator) -> int | None:
    """A year for a building. Round years were rounded, so they are spread out again."""
    low, high = apur_buildings.PERIODS.get(period, (None, None))
    if year is None or (period, year) in VAGUE:
        if high is None:
            return None
        return int(rng.triangular(OLDEST, USUAL, high)) if low is None else int(rng.integers(low, high + 1))
    reach = 6 if year % 10 == 0 else 2 if year % 5 == 0 else 0
    if reach and year < 1970:
        year += int(rng.integers(-reach, reach + 1))
        if high is not None and year > high:
            year = high
        if low is not None and year < low:
            year = low
    return year


def houses(data_dir: Path) -> list[House]:
    lock = city.lock(apur_buildings.SOURCE_ID)
    out: list[House] = []
    years: list[int | None] = []
    for layer in apur_buildings.LAYERS:
        inner = layer == "paris"
        rows = list(apur_buildings.read(lock, data_dir, layer))
        shapes = place.plane(np.array([r.shape for r in rows], dtype=object))
        areas, middles = shapely.area(shapes), shapely.get_coordinates(shapely.centroid(shapes))
        near = np.abs(middles).max(axis=1) < place.HALF * 0.985
        for row, shape, area, (x, y), inside in zip(rows, shapes, areas.tolist(), middles.tolist(), near.tolist(), strict=True):
            height = row.height or 0.0
            if not inside or area < (14 if inner else SMALLEST) or (height < LOWEST and (height or not inner)):
                continue
            for i, part in enumerate(shapely.get_parts(shape)):
                outline = clean(part, 0.6 if inner else 1.5)
                if outline is None or outline.area < 14:
                    continue
                name = f"{row.id}.{i}"
                years.append(drawn(row.year, row.period, dice(name)))
                out.append(House(name, outline, shapely.Point(x, y), height or 4.0, 0, row.slab, row.roof, inner))
    spots = np.array([[h.middle.x, h.middle.y] for h in out])
    known = np.array([y is not None for y in years])
    dated = np.array([y for y in years if y is not None])
    _, nearest = cKDTree(spots[known]).query(spots)
    for house, year, i in zip(out, years, nearest.tolist(), strict=True):
        house.start = int(dated[i]) if year is None else year
    return out


def look(house: House, church: bool, rng: np.random.Generator) -> tuple[str, str]:
    """A kind, and how its roof is: steep, sloped or flat."""
    area, height, year = house.shape.area, house.height, house.start
    if church:
        return "church", "sloped"
    if house.slab or height < 3.6:
        return "hall", "flat"
    if height > TOWER and year > 1955:
        return "glass" if rng.random() < 0.45 else "slab", "flat"
    if area > 900 and height < 13 and year > 1850:
        return "hall", "flat"
    stone_roof = house.roof in ("M", "V")
    if year <= 1850:
        return "plastered", "sloped" if house.roof == "T" or rng.random() < 0.4 else "steep"
    if height < 10.5 and (area < 220 or not house.inner):
        return "pavilion", "sloped" if year < 1960 or rng.random() < 0.7 else "flat"
    if year <= 1918:
        return "haussmann", "flat" if stone_roof and height > 8 and rng.random() < 0.5 else "steep"
    if year <= 1945:
        return "slab" if area > 900 or rng.random() < 0.6 else "flats", "steep" if house.roof == "A" and rng.random() < 0.35 else "flat"
    return "slab", "steep" if house.roof == "A" and year > 1980 and rng.random() < 0.3 else "flat"


def buildings(found: list[House], features: list[Feature]) -> list[Building]:
    """Everything that stands today."""
    churches = shapely.STRtree([place.plane(f.shape) for f in features if f.tags.get("building") in CHURCHES and f.shape.geom_type.endswith("Polygon")])
    hits = set(churches.query([h.middle for h in found], predicate="within")[0].tolist())
    out = []
    for i, house in enumerate(found):
        own = dice(house.name + "look")
        kind, roof = look(house, i in hits, own)
        building = Building(house.shape, kind, house.height, house.start, place.NOW, seed=int(own.integers(1, 32000)))
        if roof == "sloped":
            # Heights reach to the middle of the roof.
            building = roofed(building, 0.8 if kind == "church" else 0.62)
            building.height = max(building.height - building.rise * 0.5, 2.6)
        elif roof == "steep":
            building = mansard(building) if house.height > 8 else roofed(building, 0.6)
            building.height = max(building.height - building.rise * 0.6, 2.6)
        out.append(building)
    return out
