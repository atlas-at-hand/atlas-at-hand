"""Today's buildings of Dubrovnik with the years they were built, and the houses that stood on their lots before.

The outlines are OpenStreetMap's. Hardly any has a year. Inside the walls it often draws a whole block as one, so those are cut into lots of the size that
the old houses have. The streets were laid out by the statute of 1272 and after the fire of 1296, and have kept their lines, so the houses since then stand on
today's lots. Each lot has a story by chance, with shares that follow the books (content/dubrovnik/README.md): houses of wood until about 1412, a fifth of a
century here and there, the earthquake of 1520, that of 6 April 1667 with its fire, which ended most, and the roofs that the shells of 1991 broke open.
Outside the walls, satellites give the years since 1975 and outlines drawn by hand (`later`) those before.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started

FIRE, WOOD_ENDS, QUAKES, QUAKE, SIEGE = 1296, (1406, 1413), 1520, 1667, 1991
# The shares of the houses inside the walls that the earthquakes ended. For 1667 the books only say that most fell or burned.
FELL_1520, FELL_1667 = 0.1, 0.72
# UNESCO's survey of December 1991 found 56 in a hundred buildings damaged, 11 heavily and one burned. The map opens the roofs of so many.
OPENED = 0.11
# A house before today's lasted about so many years, if nothing took it first.
LASTS = (130, 330)
# Lots inside the walls, in square metres, and from what size an outline is a block of several houses.
LOT, BLOCK = 135, 215
# How even the rows along the Placa are, which the republic had built after 1667 to one plan: from the street's middle, and their height.
ROW, ROW_HEIGHT = 27, 13.4
# Outside this many metres from the middle, outlines lose corners that do not show, and sheds are left out: metres, tolerance, smallest area.
DETAIL = ((3_400, 0.45, 16), (99_000, 1.2, 34))
LEVEL = 3.2


def outlines(features: list, taken: set[str], walled: BaseGeometry) -> list[Outline]:
    """Today's buildings. Blocks inside the walls are cut into lots, each with a name of its own."""
    out = []
    shapely.prepare(walled)
    for row in today.outlines(features, taken):
        if walled.contains(row.middle):
            if row.shape.area <= BLOCK or row.tags["building"] in CHURCHES:
                out.append(row)
                continue
            whole = clean(shapely.Polygon(row.shape.exterior), 0.8) or row.shape
            for i, piece in enumerate(halves(whole.intersection(row.shape), LOT, 0.0, dice(row.name))):
                lot = clean(piece, 0.5)
                if lot is not None and lot.area > 22:
                    out.append(Outline(f"{row.name}/{i}", row.tags, lot, lot.centroid))
            continue
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if np.hypot(row.middle.x, row.middle.y) < reach)
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def old_town(row: Outline, placa: BaseGeometry, rng: np.random.Generator) -> Iterator[Building]:
    """Every house that stood on a lot inside the walls since the fire of 1296."""
    seed = int(rng.integers(1, 32000))
    shape = shapely.geometry.polygon.orient(row.shape)
    small = shape.area < 45
    along = placa.distance(row.middle) < ROW
    first = FIRE + int(rng.triangular(1, 6, 28))
    wooden, hit_1520, hit_1667 = rng.random() < 0.6, rng.random() < FELL_1520, rng.random() < (0.92 if along else FELL_1667)
    while first < place.NOW - 5:
        wood = wooden and first < WOOD_ENDS[0] - 4
        until = place.NOW
        if wood:
            until = int(rng.integers(WOOD_ENDS[0], WOOD_ENDS[1] + 1))
        elif first < QUAKE:
            until = first + int(rng.integers(*LASTS))
            if first < QUAKES < until and hit_1520:
                until = QUAKES
            if until > QUAKE - 25:
                until = QUAKE if hit_1667 else place.NOW
        height = (rng.uniform(3.4, 6.4) if wood else rng.uniform(6, 10.5) if first < 1420 else rng.uniform(8.5, 13.5) if first < QUAKE else rng.uniform(9.5, 14.2)) * (0.75 if small else 1)
        if along and first > QUAKE:
            height = ROW_HEIGHT
        yield from standing(roofed(Building(shape, "wooden" if wood else "ragusan", float(height), first, until, seed=seed), 0.42), rng)
        first = until + (int(rng.triangular(3, 14, 38 if along else 85)) if until == QUAKE else int(rng.integers(1, 7)) if until == QUAKES else 0)


def standing(house: Building, rng: np.random.Generator) -> Iterator[Building]:
    """A house, with its roof open from the shells of 1991 until its repair for a share of them. Which ones is chance."""
    if house.end < place.NOW or rng.random() >= OPENED:
        yield house
        return
    mended = SIEGE + int(rng.triangular(2, 4, 9))
    yield Building(house.shape, house.kind, house.height, house.start, SIEGE, house.roof, house.rise, house.inset, house.seed)
    yield Building(house.shape, "roofless", house.height * 0.96, SIEGE, mended, seed=house.seed)
    yield Building(house.shape, house.kind, house.height, mended, place.NOW, house.roof, house.rise, house.inset, house.seed)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, walled: BaseGeometry, seed: int = 1910) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=60)
    inside, placa = prep(walled), place.line(geography["placa"])
    out: list[Building] = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        if inside.contains(row.middle):
            out += old_town(row, placa, own)
            continue
        year = started(row.tags, own)
        if year is None:
            reached = later.year(row.middle, own)
            year = min(drawn, reached) if reached and own.random() < 0.6 else drawn
            if year < 1968 and not reached:
                # The first pictures are from 1975. The villages outside the drawn outlines have old houses among the new.
                year = int(own.integers(1780, 1940)) if own.random() < 0.3 and row.shape.area < 260 else int(own.integers(1955, 1978))
        kind, height = looks(row, year, usual, own)
        house = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        sloped = {"ragusan": 1.0, "villa": 0.9, "church": 1.0, "flats": 0.85, "polykatoikia": 0.5}.get(kind, 0)
        out.append(roofed(house, 0.4) if own.random() < sloped else house)
    return out


def looks(row: Outline, year: int, usual: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height outside the walls. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    height = float(np.clip(round((usual or 6) * rng.uniform(0.85, 1.5) / LEVEL), 1, 9)) * LEVEL + 0.8
    if area < 110:
        height = min(height, 7.4)
    if use in CHURCHES:
        return "church", min(5 + area**0.5 * 0.35, 14)
    if use in SMALL or area < 26:
        return "hall", 2.8
    if use in HALLS or (area > 2400 and use in ("yes", "school", "sports_hall")):
        return "hall", min(height, rng.uniform(6, 12))
    if levels and levels < 25:
        height = levels * LEVEL + 0.8
    if tagged and 2 < tagged < 90:
        height = tagged
    if year < 1946:
        return "ragusan", min(height, 11.0)
    if use in HOUSES or height < 9.5:
        return "villa", height
    return ("flats" if rng.random() < 0.6 else "polykatoikia"), height
