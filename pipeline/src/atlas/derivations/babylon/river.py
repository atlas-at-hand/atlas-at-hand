"""The Euphrates at Babylon in its old bed and in today's, and the canals and moats of each age.

In the time of Nebuchadnezzar the river ran straight through the inner city, along the west side of the palaces, of the
temple tower and of Esagila. Later its main course moved to the west, where it covers part of the old western city.
Koldewey's plan shows both beds. When it moved is not known; content/babylon/geography.yaml says which year is drawn.
Today's river and ponds are OpenStreetMap's.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad.river import dug
from atlas.derivations.baghdad.river import today as todays
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Points of a course lie this far apart, in metres, and its bends are rounded over this many of them on each side.
STEP, ROUNDED = 20.0, 5
# Pieces of the river smaller than this many square metres are no river.
TANK = 5000


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The river of today, and all water of today that is large enough to read as water."""
    river, whole = todays(features, inland)
    # The map has the round tanks of the waterworks as pieces of river too.
    tanks = shapely.union_all([p for p in place.polygons(river) if p.area < TANK])
    return river.difference(tanks), whole.difference(tanks)


def course(points: list[list[float]]) -> BaseGeometry:
    """A course of which every point has its own width, with its bends a little rounded."""
    spots = np.array([place.spot(p[:2]) for p in points])
    line = shapely.LineString(spots)
    at = [line.project(shapely.Point(s)) for s in spots]
    reach = np.arange(0, line.length + STEP, STEP)
    x, y, wide = (_rounded(np.interp(reach, at, values)) for values in (spots[:, 0], spots[:, 1], [p[2] / 2 for p in points]))
    rounds = [shapely.Point(a, b).buffer(w, 12) for a, b, w in zip(x, y, wide, strict=True)]
    return shapely.union_all([shapely.convex_hull(shapely.union_all([p, q])) for p, q in zip(rounds, rounds[1:], strict=False)])


def _rounded(values: np.ndarray) -> np.ndarray:
    size = 2 * ROUNDED + 1
    return np.convolve(np.pad(values, ROUNDED, mode="edge"), np.ones(size) / size, mode="valid")


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and the water until each year in which the river moved, or a canal, a moat or a pond came or went."""
    entry = geography["river"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    old = entry["old"]
    x, y = place.spot(old["joins"])
    # Below the place where the two beds meet, the old river ran in today's bed.
    bed = shapely.union_all([rough(course(old["points"]), 5.0, 260), river.intersection(shapely.box(x, -place.HALF, place.HALF, y))]).buffer(8).buffer(-8)
    moved = place.year(old["until"])
    lines = [(rough(course([[*p, c["width"]] for p in c["points"]]), min(3.0, c["width"] / 8), 160), place.year(c["from"]), place.year(c["to"])) for c in entry["canals"]]
    made = dug(geography, whole)
    # Today's other ponds: hollows of the brick diggers, ponds for fish, and water that rose in the low ground.
    rest = whole.difference(shapely.union_all([river, *(shape for shape, _ in made)]))
    turns = sorted({moved, entry["ponds_from"]} | {y for _, start, end in lines for y in (start, end) if y < place.NOW} | {year for _, year in made})
    ages = []
    for at, then in zip([place.here().first, *turns], turns, strict=False):
        parts = [bed if at < moved else river, *(shape for shape, start, end in lines if start <= at < end), *(shape for shape, year in made if year <= at)]
        if at >= entry["ponds_from"]:
            parts.append(rest)
        ages.append((then - 1, shapely.union_all(parts).intersection(window)))
    return Waters(whole, ages)


def on_land(houses: list[Building], waters: Waters) -> list[Building]:
    """The houses in the years in which their ground was land. The western city stood where the river runs today, so a
    house there ends when the river comes, and one in the old bed waits until it has gone."""
    starts = [place.here().first, *(until + 1 for until, _ in waters.ages)]
    spans = [*zip(starts, starts[1:], strict=False), (starts[-1], place.NOW)]
    shapes = [shape for _, shape in waters.ages] + [waters.today]
    middles = shapely.points([b.shape.centroid.coords[0] for b in houses])
    wet = np.array([shapely.contains(shape, middles) for shape in map(_prepared, shapes)])
    out = []
    for i, b in enumerate(houses):
        for (start, end), under in zip(spans, wet[:, i], strict=True):
            if not under or b.end <= start or b.start >= end:
                continue
            if b.start < start:
                b.end = start
            else:
                b.start = min(end, place.NOW) + b.seed % 40
        if b.end - b.start >= 8:
            out.append(b)
    return out


def _prepared(shape: BaseGeometry) -> BaseGeometry:
    shapely.prepare(shape)
    return shape
