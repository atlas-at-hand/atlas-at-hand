"""Today's buildings of Thessaloniki with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and hardly any carries a year. Most are blocks of flats from between 1955 and 1985. On
the ground that burned in 1917 about a third are from the first years of the new plan. Outside the walls the villas along
the sea and the refugees' small houses came first, which are drawn on today's lots, an assumption. Elsewhere satellites
tell when the ground was built on.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.importers.osm import Feature

# Today's lots that are larger had several houses before.
LOT = 330
# The share of lots that were still yards and gardens when the flats came.
OPEN = 0.2
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 80
# Outside this many metres from the middle, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((2_600, 0.6, 18), (5_000, 1.2, 40), (99_000, 2.0, 70))


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    out = []
    for row in today.outlines(features, taken):
        far = max(abs(row.middle.x), abs(row.middle.y))
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        shape = clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def looks(tags: dict[str, str], area: float, year: int, *, middle: float, upper: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual.

    `middle` is 1 in the middle of the city and falls to 0 at its edge. Houses in the `upper` town stay low by law.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(6 + area**0.5 * 0.3, 18)
    elif use in SMALL or area < 34:
        kind, height = "hall", 3.0
    elif use in HALLS or (area > 1900 and use not in ("apartments", "residential")):
        kind, height = "hall", rng.uniform(6, 11)
    elif upper:
        kind, height = "plastered" if rng.random() < 0.45 else "villa", 3.0 * int(rng.integers(2, 4)) + 0.6
    elif use in HOUSES or (area < 170 and rng.random() > 0.3 + 0.8 * middle):
        kind, height = "villa", rng.uniform(3.4, 7.8)
    else:
        # Six to eight floors in the middle, two to four at the edge.
        floors = 2.6 + 4.2 * middle + rng.normal(0, 0.9)
        kind, height = "neoclassical" if year < 1940 else "polykatoikia", 3.2 * max(2, round(floors - (1.5 if year < 1940 else 0))) + 0.9
    if levels and levels < 40:
        height = levels * 3.2 + 0.9
        if kind == "villa" and levels > 3:
            kind = "polykatoikia"
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 110 and not number(tags.get("min_height")):
        height = tagged
    if year < 1940 and kind != "church":
        # Floors that the map gives were often added later.
        height = min(height, rng.uniform(11, 17))
    if height > 42 and year > 1965:
        kind = "glass"
    return kind, height


def houses_before(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Iterator[Building]:
    """What stood on a lot from when the town reached it until today's building."""
    lot = clean(shapely.Polygon(shape.exterior), 1.2) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.7, 1.5, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT else [lot]
    for piece in pieces:
        if rng.random() < OPEN:
            continue
        first = min(start + int(rng.integers(0, 6)), end - 5)
        # The refugees' houses had one floor, the villas of the years before two or three.
        if start >= 1914 or rng.random() < 0.4:
            kind, height = "plastered" if rng.random() < 0.6 else "villa", rng.uniform(3, 4.2)
        else:
            kind, height = "neoclassical", rng.choice([4.8, 8.6, 8.6, 11.8]) * rng.uniform(0.93, 1.07)
        yield roofed(Building(shapely.geometry.polygon.orient(piece), kind, float(height), first, end, seed=int(rng.integers(1, 32000))), 0.38)


def won(waters: Waters, points: np.ndarray) -> np.ndarray:
    """The year from which each point has been land, or 0 where it always was."""
    years = np.zeros(len(points), int)
    for until, water in waters.ages:
        years[shapely.contains_xy(water, points[:, 0], points[:, 1])] = until
    return years


def buildings(rows: list[Outline], data_dir: Path, geography: dict, waters: Waters, seed: int = 1917) -> list[Building]:
    """Everything that stands today, and what stood on the lots of the suburbs before."""
    points = np.array([[r.middle.x, r.middle.y] for r in rows])
    seen = built.years(built.shares(data_dir, *points.T), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=6)
    walled, upper = (prep(place.area(a)) for a in (geography["walled"], geography["lanes"]["old"]))
    fire = next(prep(place.area(f["area"])) for f in geography["fires"] if f["year"] == 1917)
    out: list[Building] = []
    for row, drawn, since in zip(rows, seen.tolist(), won(waters, points).tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        near, inside, high = max(1 - middle.distance(shapely.Point(-200, 1500)) / 7500, 0), walled.contains(middle), upper.contains(middle)
        known = started(tags, own)
        reached = None if inside else later.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        if known and known < 1850 and tags["building"] not in CHURCHES:
            known = None
        first = None
        if known:
            year = known
        elif tags["building"] in CHURCHES:
            year = int(own.integers(max(1870, reached or 1900), 1985)) if inside or (reached or 1990) < 1980 else drawn
        elif inside and fire.contains(middle):
            # The first houses of the new plan had two to five floors, and many gave way to flats later.
            year = int(own.integers(1922, 1937)) if own.random() < 0.34 else int(own.triangular(1951, 1962, 1984))
            first = int(own.integers(1921, 1932)) if year > 1945 and own.random() < 0.92 else None
        elif high:
            year = int(own.integers(1875, 1928)) if shape.area < 220 and own.random() < 0.16 else int(own.triangular(1950, 1982, 2008))
        elif inside:
            year = int(own.integers(1890, 1936)) if shape.area < 420 and own.random() < 0.1 else int(own.triangular(1951, 1964, 1988))
        elif reached is None:
            year = drawn
        else:
            year = max(int(own.triangular(1951, 1970, 1996)), drawn if drawn > 1990 else 0)
        if since:
            year = max(year, since + int(own.integers(1, 12)))
            reached = max(reached, since) if reached is not None else None
        kind, height = looks(tags, shape.area, year, middle=min(1.0, near * 1.15), upper=high, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        sloped = {"church": 1, "villa": 0.6, "plastered": 1, "neoclassical": 0.4}.get(kind, 0)
        out.append(roofed(building, 0.4) if own.random() < sloped else building)
        if first and first < year - 8 and kind != "hall":
            out.append(roofed(Building(shapely.Polygon(shape.exterior), "neoclassical", float(own.choice([4.6, 8.2, 11.6, 14.8])), first, year, seed=int(own.integers(1, 32000))), 0.3))
        elif reached is not None and reached < year - 8 and shape.area > 45 and kind != "hall":
            out += houses_before(shape, reached, year, own)
    return out
