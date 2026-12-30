"""Today's buildings of Dublin: outlines from OpenStreetMap, with years from the National Inventory of Architectural
Heritage where it has surveyed them.

The inventory gives a span of years for about 7,000 buildings around the city, most of them of the 18th and 19th
century. Its point lies inside the building's outline. Other buildings take their year from `start_date` where
OpenStreetMap has one, or else from the hand-drawn outlines of the growing town: in the Georgian and Victorian quarters
some still stand from the years the town reached them, and the rest were built again later. Outside those outlines, and
for later rebuilding, satellites tell when the ground was built on (city/built.py). Heights are OpenStreetMap's height or
floors where it has them, which is for about a third of the buildings.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.lots import Growth
from atlas.derivations.dublin.waters import Ages
from atlas.derivations.london.modern import House
from atlas.importers import niah
from atlas.importers.osm import Feature

# Sheds and garages are left out: square metres in the middle and beyond it, and where the middle ends in metres.
SMALLEST, MIDDLE = (28, 48), 3000
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 50
# Until these years hardly any house was taller than this many metres. Taller ones without a year took the place of others.
TALL = ((1890, 24), (1950, 36))
# The share of houses of the town before 1840 that still stand from then, and from the 19th century, where the inventory
# does not know them. Most of what it does not list there was built again, in the 1960s to today.
GEORGIAN, VICTORIAN = 0.12, 0.3
# Of a quarter of the late 19th century, the share of houses that still stand from when it was built.
TERRACES = 0.75
# The inventory lists the old halls, markets and warehouses. Larger outlines that it does not list, in square metres, are
# offices and shops built over several older lots.
LARGE = 1500
# A large outline that holds records more than this many years apart is a later building behind fronts that were kept.
KEPT_FRONTS = 20
NAVE = 14.0


def _surveyed(data_dir: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The inventory's places on the plane, and the first and last year of each."""
    found = list(niah.read(city.lock(niah.SOURCE_ID), data_dir))
    x, y = place.to_plane([r.lon for r in found], [r.lat for r in found])
    return np.column_stack([x, y]), np.array([r.first for r in found]), np.array([r.last for r in found])


def houses(features: list[Feature], taken: set[str], growth: Growth, data_dir: Path, years: dict[str, int], shore: Ages) -> list[House]:
    """Today's houses. `years` are those of buildings that the sources give wrongly."""
    found = [o for o in today.outlines(features, taken) if o.tags["building"] not in today.SMALL and o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > MIDDLE)]]
    shapes = np.array([o.shape for o in found], dtype=object)
    spots = shapely.get_coordinates(shapely.centroid(shapes))
    points, firsts, lasts = _surveyed(data_dir)
    house, row = shapely.STRtree(shapely.points(points)).query(shapes, predicate="contains")
    known: dict[int, tuple[int, int]] = {}
    newest: dict[int, int] = {}
    for h, r in zip(house.tolist(), row.tolist(), strict=True):
        if firsts[r]:
            newest[h] = max(newest.get(h, 0), int(firsts[r]))
        # Of several inside one outline, the oldest counts, as a front often stands before a later back.
        if firsts[r] and (h not in known or firsts[r] < known[h][0]):
            known[h] = (int(firsts[r]), int(max(lasts[r], firsts[r])))
    seen = built.years(built.shares(data_dir, *spots.T), np.array([today.dice(o.name).random() for o in found]))
    means = built.heights(data_dir, *spots.T)
    out = []
    for i, outline in enumerate(found):
        own = today.dice(outline.name)
        tags, middle = outline.tags, outline.middle
        if i in known and outline.shape.area > LARGE and newest[i] - known[i][0] > KEPT_FRONTS:
            del known[i]
        listed = i in known
        if outline.name.split(".")[0] in years:
            year = years[outline.name.split(".")[0]]
        elif (start := today.started(tags, own)) is not None:
            year = start
        elif listed:
            first, last = known[i]
            year = int(own.integers(first, last + 1))
        else:
            year = _guessed(middle, int(seen[i]), growth, shore, own, outline.shape.area)
        tagged = today.number(tags.get("height"))
        levels = today.number(tags.get("building:levels"))
        top = tagged if tagged and 2 < tagged < 200 else (levels * 3.2 + 1.0 if levels and levels < 60 else 0.0)
        if not top and year > 1960 and means[i] > 0 and tags["building"] not in today.HOUSES and outline.shape.area > 300:
            top = float(np.clip(means[i] * own.uniform(0.8, 1.3), 6, 40))
        # An old map shows an earlier house where such a tall one stands now.
        if not listed and top and any(top > high and year < until for until, high in TALL):
            year = int(own.integers(1960, 2012))
        top = min(top, NAVE) if tags["building"] in today.CHURCHES else top
        out.append(House(outline.name, tags, outline.shape, *spots[i].tolist(), year, top, listed))
    return out


def _guessed(middle: shapely.Point, seen: int, growth: Growth, shore: Ages, own: np.random.Generator, area: float = 0.0) -> int:
    """A year for a house that neither the inventory nor OpenStreetMap dates."""
    reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
    if (won := shore.land_since(middle)) is not None:
        reached = max(reached, won + 3) if reached is not None else None
        seen = max(seen, won + int(own.integers(3, 20)))
    later = max(seen, int(own.triangular(1955, 1995, 2022)))
    if reached is None:
        return seen
    throw = own.random()
    if area > LARGE and reached < 1915:
        return later
    if reached < 1840:
        if throw < GEORGIAN:
            return int(own.integers(max(reached, 1720), 1841))
        if throw < GEORGIAN + VICTORIAN:
            return int(own.integers(1841, 1915))
        return later
    if reached < 1915:
        if throw < TERRACES:
            return min(reached + int(own.integers(0, 22)), 1914)
        return later
    # The estates of the 20th century went up in one go, and some were built over later.
    return seen if seen > reached + 25 else reached + int(own.integers(0, 6))


def burned_out(standing: list, old: list, area: dict, seed: int = 1922, rebuilt: tuple[int, int] = (2, 12)) -> None:
    """Houses in an area that burned in a year: those before end with it, and those that stand today come after it, by so
    many years as `rebuilt` says."""
    rng = np.random.default_rng(seed)
    shape, year = prep(place.area(area["area"])), place.year(area["from"])
    for b in old:
        if b.start < year < b.end and shape.contains(b.shape.centroid):
            b.end = year
    for b in standing:
        if b.start <= year and shape.contains(b.shape.centroid):
            b.start = year + int(rng.integers(*rebuilt))
