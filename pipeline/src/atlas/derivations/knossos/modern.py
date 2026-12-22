"""Today's buildings of Heraklion and the villages around it, with the years they were built.

Outlines come from OpenStreetMap, and where it has none, from Overture Maps, which fills in what programs found in
pictures from the air (athens/gaps.py). Hardly any carries a year. Inside the hand-drawn outlines of the growing city
most are taken to be blocks of flats of 1950 to 1995, with a house of one to three floors on the same lot before, from
the year the outlines reach it; in the old town within the walls more of the older houses are left standing. Outside
the outlines the year comes from the built-up ground that satellites have seen since 1975. A building's height comes
from the floors the map gives it, and otherwise from how near the middle of the city it stands.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.athens.modern import houses_before, looks
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, Outline, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-knossos-2026"
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 90
# Outside this many metres from the palace, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((2_500, 0.45, 14), (6_000, 1.4, 45), (99_000, 2.2, 70))
# The share of the lots of the old town that still carry a house from before 1930.
LEFT = 0.4
# Nothing was built higher than this before lifts and steel.
TOWER = 40


def digs(features: list[Feature]) -> list[shapely.Polygon]:
    """The fenced grounds of excavations, which are green land today with ruins that the map counts as buildings."""
    found = [place.plane(f.shape) for f in features if f.tags.get("historic") == "archaeological_site" and f.shape.geom_type.endswith("Polygon")]
    return [p for shape in found for p in place.polygons(shapely.make_valid(shape)) if 1_000 < p.area < 200_000]


def outlines(features: list[Feature], taken: set[str], closed: BaseGeometry) -> list[Outline]:
    """Today's buildings of OpenStreetMap, but for the ruins and sheds on the grounds of the excavations."""
    out, shut = [], prep(closed)
    for row in today.outlines(features, taken):
        if row.tags["building"] not in CHURCHES and shut.contains(row.middle):
            continue
        far = max(abs(row.middle.x), abs(row.middle.y))
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def buildings(rows: list[Outline], data_dir: Path, geography: dict, seed: int = 1898) -> list[Building]:
    """Everything that stands today, and what stood on its lot from the year the city reached it."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=20)
    walled = prep(place.area(geography["later"][0]["areas"][0]))
    out: list[Building] = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        reached = later.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        if known and known < 1600 and tags["building"] not in CHURCHES:
            known = None
        old = walled.contains(middle)
        levels = number(tags.get("building:levels")) or 0
        # The houses of the nineteenth century and before that are still standing, most of them in the old town.
        if known is None and old and shape.area < 460 and levels < 4 and own.random() < LEFT:
            start = int(own.integers(1700, 1930)) if own.random() < 0.3 else int(own.integers(1860, 1930))
            height = levels * 4.0 + 0.8 if levels else own.choice([4.4, 8.0, 8.0, 11.6]) * own.uniform(0.93, 1.07)
            out.append(roofed(Building(shape, "venetian" if start < 1800 else "neoclassical", float(height), start, place.NOW, seed=int(own.integers(1, 32000))), 0.36))
            continue
        if known:
            year = known
        elif tags["building"] in CHURCHES:
            year = int(own.integers(max(1850, reached or 1920), 1990)) if (reached or 1920) < 1985 else drawn
        elif reached is None:
            year = drawn
        elif old and own.random() < 0.12:
            year = int(own.integers(1928, 1941))
        else:
            year = max(int(own.triangular(1950, 1968, 1995)), drawn if drawn > 1990 else 0)
        near = max(1 - middle.distance(shapely.Point(place.spot([35.3405, 25.1340]))) / 4200, 0.0)
        kind, height = looks(tags, shape.area, year, middle=min(1.0, near * 1.2), rng=own)
        if year < 1955:
            height = min(height, 16.0)
        height = min(height, TOWER if year > 1965 else 24.0)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        sloped = {"church": 1, "villa": 0.6}.get(kind, 0)
        out.append(roofed(building, 0.42) if own.random() < sloped else building)
        if reached is not None and reached < year - 8 and shape.area > 45 and kind != "hall":
            out += houses_before(shape, reached, year, own, old)
    return out
