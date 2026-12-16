"""Today's buildings of Athens and Piraeus with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, with what it lacks from Overture (gaps.py), and hardly any carries a year. Most are blocks of flats from between 1950 and 1985, the
polykatoikies, in the place of houses with one or two floors. Those are drawn on today's lots, which is an assumption,
from the year the hand-drawn outlines of the town reach them. Elsewhere satellites tell when the ground was built on.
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
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.importers.osm import Feature

# Today's lots that are larger had several houses before.
LOT = 330
# The share of lots that were still yards and gardens when the flats came.
OPEN = 0.2
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 95
# Outside this many metres from the Acropolis, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((3_800, 0.45, 14), (7_500, 1.5, 50), (99_000, 2.2, 70))


def digs(features: list[Feature]) -> list[shapely.Polygon]:
    """The fenced grounds of excavations, which are green land today with ruins that the map counts as buildings."""
    found = [place.plane(f.shape) for f in features if f.tags.get("historic") == "archaeological_site" and f.shape.geom_type.endswith("Polygon")]
    return [p for shape in found for p in place.polygons(shapely.make_valid(shape)) if 2_500 < p.area < 100_000]


def outlines(features: list[Feature], taken: set[str], closed: BaseGeometry) -> list[Outline]:
    """Today's buildings of OpenStreetMap, but for ruins and sheds on `closed` land."""
    out = []
    shut = prep(closed)
    for row in today.outlines(features, taken):
        if row.tags["building"] not in CHURCHES and shut.contains(row.middle):
            continue
        far = max(abs(row.middle.x), abs(row.middle.y))
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def looks(tags: dict[str, str], area: float, year: int, *, middle: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual.

    `middle` is 1 in the middle of Athens or Piraeus and falls to 0 at the edge of the city.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(6 + area**0.5 * 0.3, 18)
    elif use in SMALL or area < 34:
        kind, height = "hall", 3.0
    elif use in HALLS or (area > 1900 and use not in ("apartments", "residential")):
        kind, height = "hall", rng.uniform(6, 11)
    elif use in HOUSES or (area < 170 and rng.random() > 0.35 + 0.75 * middle):
        kind, height = "villa", rng.uniform(3.4, 7.6)
    else:
        # Five to seven floors in the middle, two to four outside.
        floors = 2.4 + 3.6 * middle + rng.normal(0, 0.9)
        kind, height = "polykatoikia", 3.2 * max(2, round(floors)) + 0.9
    if levels and levels < 40:
        height = levels * 3.2 + 0.9
        if kind == "villa" and levels > 3:
            kind = "polykatoikia"
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 110 and not number(tags.get("min_height")):
        height = tagged
    if height > 42 and year > 1965:
        kind = "glass"
    return kind, height


def houses_before(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, near: bool) -> Iterator[Building]:
    """What stood on a lot from when the town reached it until today's building."""
    lot = clean(shapely.Polygon(shape.exterior), 1.2) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.7, 1.5, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT else [lot]
    for piece in pieces:
        if rng.random() < OPEN:
            continue
        first = min(start + int(rng.integers(0, 6)), end - 5)
        # Small houses with one floor in the quarters of the refugees, larger ones with two or three in the old middle.
        small = start >= 1922 or not near
        kind, height = ("villa", rng.uniform(3, 4.2)) if small and rng.random() < 0.75 else ("neoclassical", rng.uniform(4, 6) if small else rng.choice([4.6, 8.4, 8.4, 12.0]) * rng.uniform(0.93, 1.07))
        yield roofed(Building(shapely.geometry.polygon.orient(piece), kind, float(height), first, end, seed=int(rng.integers(1, 32000))), 0.36)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, shores: Shores, low: BaseGeometry, seed: int = 1834) -> list[Building]:
    """Everything that stands today, and what stood on the lots of the 19th and early 20th century before.

    Nothing high may be built on `low` land, the old town around the Acropolis.
    """
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=6)
    plaka, anafiotika, old = (prep(place.area(geography[name])) for name in ("plaka", "anafiotika", "middle"))
    around = prep(low)
    harbour = shapely.Point(place.spot([37.9430, 23.6480]))
    out: list[Building] = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        # The outlines are drawn with straight lines, and a town ends in scattered houses.
        known, reached = started(tags, own), later.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        if known and known < 1834 and tags["building"] not in CHURCHES:
            known = None
        if won := shores.land_since(middle):
            reached = max(reached, won) if reached is not None else None
            drawn = max(drawn, won + int(own.integers(1, 12)))
        if anafiotika.contains(middle) and shape.area < 130:
            year = int(own.integers(1860, 1900))
            out.append(Building(shape, "villa", own.uniform(2.8, 4.4), year, place.NOW, seed=int(own.integers(1, 32000))))
            continue
        levels = number(tags.get("building:levels")) or 0
        # How many houses of the 19th and early 20th century are left.
        left = 0.62 if plaka.contains(middle) else 0.17 if old.contains(middle) else 0.035
        if known is None and reached is not None and reached < 1922 and shape.area < 520 and levels < 4 and own.random() < left:
            start = int(own.integers(max(reached, 1840), 1926))
            height = levels * 4.1 + 0.8 if levels else own.choice([4.6, 8.4, 8.4, 8.4, 12.0]) * own.uniform(0.93, 1.07)
            out.append(roofed(Building(shape, "neoclassical", float(height), start, place.NOW, seed=int(own.integers(1, 32000))), 0.36))
            if start - reached > 12:
                out += houses_before(shape, reached, start, own, True)
            continue
        if known:
            year = max(known, won) if won else known
        elif tags["building"] in CHURCHES:
            year = int(own.integers(max(1840, reached or 1920), 1985)) if (reached or 1920) < 1980 else drawn
        elif reached is None:
            year = drawn
        elif old.contains(middle) and own.random() < 0.09:
            # The first blocks of flats, in the middle of the city.
            year = int(own.integers(1928, 1941))
        else:
            year = max(int(own.triangular(1949, 1965, 1992)), drawn if drawn > 1990 else 0)
        near = max(1 - middle.distance(shapely.Point(0, 600)) / 7000, 0.75 * (1 - middle.distance(harbour) / 3500), 0)
        kind, height = looks(tags, shape.area, year, middle=min(1.0, near * 1.25), rng=own)
        if kind == "polykatoikia" and around.contains(middle):
            height = min(height, 3.2 * int(own.integers(2, 4)) + 0.9)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        sloped = {"church": 1, "villa": 0.55}.get(kind, 0)
        out.append(roofed(building, 0.4) if own.random() < sloped else building)
        if reached is not None and reached < year - 8 and shape.area > 45 and kind != "hall":
            out += houses_before(shape, reached, year, own, old.contains(middle))
    return out
