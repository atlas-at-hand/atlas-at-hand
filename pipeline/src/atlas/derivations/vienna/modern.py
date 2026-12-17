"""Today's buildings of Vienna: outlines from OpenStreetMap, with periods, years, types and heights from the city.

The city's survey gives each building one of ten periods, its type and, from its model of buildings, its height. About
one address in five has a year of its own. Outside the city, in Lower Austria, the years come from satellites (city/built.py)
and the heights from OpenStreetMap or a guess.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.london.modern import _joined, _outline
from atlas.derivations.vienna.ogd import Ogd

# Sheds and garages are left out: square metres in the middle and beyond it, and where the middle ends in metres.
SMALLEST, MIDDLE = (28, 48), 3500
# Types of the city's survey (BAUTYP).
FARMHOUSES, BURGHERS, PALACES = {1, 2, 3, 4}, {5, 6, 7, 8}, {9, 30}
TENEMENTS = {10, 11, 12, 13, 14, 15, 16, 17, 20}
COUNCIL, ESTATES, VILLAS = {18, 19}, {21, 22}, {23, 24}
WORKS = {32, 35, 38, 39, 40}
CHURCHES = {28}
# A year for a house of which nothing is known.
UNKNOWN = 1965
NAVE = 16.0


@dataclass
class House:
    name: str
    tags: dict[str, str]
    shape: shapely.Polygon
    x: float
    y: float
    start: int
    # Metres to the top of the roof, or 0 where nobody measured it.
    height: float
    # The city's type of building, or 0.
    type: int


def _most(a: np.ndarray, b: np.ndarray, share: np.ndarray, count: int) -> np.ndarray:
    """For each of `count` things, the partner `b` that shares the most with it, or -1."""
    best, out = np.zeros(count), np.full(count, -1)
    order = np.argsort(share)
    best[a[order]] = share[order]
    out[a[order]] = b[order]
    return out


def _heights(shapes: np.ndarray, data: Ogd) -> np.ndarray:
    """The height of each outline: that of the parts of the city's model that cover most of it, reaching up to the highest
    part that covers a third of it. A part counts for the outline that holds a point inside it."""
    parts, tops = data.heights()
    b, a = shapely.STRtree(shapes).query(shapely.point_on_surface(parts), predicate="within")
    share = shapely.area(parts[b]) / np.maximum(shapely.area(shapes[a]), 1)
    keep = share >= 0.02
    a, b, share = a[keep], b[keep], share[keep]
    # Down the parts of each outline from the highest, until they cover a third of it.
    order = np.lexsort((-tops[b], a))
    a, b, share = a[order], b[order], share[order]
    total = np.cumsum(share)
    first = np.r_[0, np.flatnonzero(np.diff(a)) + 1]
    total -= np.repeat(total[first] - share[first], np.diff(np.r_[first, len(a)]))
    hits = np.flatnonzero(total >= 0.33)
    out = np.zeros(len(shapes))
    reached, at = np.unique(a[hits], return_index=True)
    out[reached] = tops[b[hits[at]]]
    # An outline inside a larger part takes its height.
    _within(out, shapes, parts, tops)
    return out


def _within(out: np.ndarray, shapes: np.ndarray, parts: np.ndarray, values: np.ndarray, empty: float = 0) -> None:
    """Outlines that have no value yet take that of the part that holds a point inside them."""
    open_ = np.flatnonzero(out == empty)
    i, j = shapely.STRtree(parts).query(shapely.point_on_surface(shapes[open_]), predicate="within")
    out[open_[i]] = values[j]


def houses(features: list, taken: set[str], data: Ogd, data_dir: Path, city_ground: shapely.Geometry) -> list[House]:
    """Today's houses. `city_ground` is the ground of the City of Vienna, where its survey has them."""
    found = [o for o in today.outlines(features, taken) if o.tags["building"] not in today.SMALL and o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > MIDDLE)]]
    shapes = np.array([o.shape for o in found], dtype=object)
    spots = shapely.get_coordinates(shapely.centroid(shapes))
    parts, spans, types = data.periods()
    # A part of the city's survey belongs to the outline that holds a point inside it.
    b, a = shapely.STRtree(shapes).query(shapely.point_on_surface(parts), predicate="within")
    share = shapely.area(parts[b]) / np.maximum(shapely.area(shapes[a]), 1)
    known = spans[b, 1] > 0
    period = _most(a[known], b[known], share[known] + 1e-3, len(found))
    kind = _most(a, b, share + 1e-3 * (types[b] > 0), len(found))
    _within(period, shapes, parts, np.where(spans[:, 1] > 0, np.arange(len(parts)), -1), -1)
    _within(kind, shapes, parts, np.arange(len(parts)), -1)
    height = _heights(shapes, data)
    years = _years(data)
    house, point = shapely.STRtree(years[0]).query(shapes, predicate="contains")
    own = np.zeros(len(found), int)
    np.maximum.at(own, house, years[1][point])
    shapely.prepare(city_ground)
    inside = shapely.contains_xy(city_ground, *spots.T)
    outside = np.flatnonzero(~inside)
    starts = np.zeros(len(found), int)
    if len(outside):
        starts[outside] = built.years(built.shares(data_dir, *spots[outside].T), np.array([today.dice(found[i].name + "year").random() for i in outside]))
    for i, outline in enumerate(found):
        rng = today.dice(outline.name)
        year = today.started(outline.tags, rng) or own[i] or None
        if year is None and period[i] >= 0:
            first, last = spans[period[i]]
            year = int(rng.integers(max(first, 1450 if first < 1683 else first), last + 1))
        if year:
            starts[i] = year
    _from_neighbours(starts, spots)
    out = []
    for i, outline in enumerate(found):
        top = float(height[i]) or (today.number(outline.tags.get("height")) or (today.number(outline.tags.get("building:levels")) or 0) * 3.2 + 1.0)
        top = min(top, NAVE) if outline.tags["building"] in today.CHURCHES else top
        out.append(House(outline.name, outline.tags, outline.shape, *spots[i].tolist(), int(starts[i]), top if top > 2.5 else 0.0, int(types[kind[i]]) if kind[i] >= 0 else 0))
    return out


def _years(data: Ogd) -> tuple[np.ndarray, np.ndarray]:
    """Addresses with a year of their own."""
    points, years = [], []
    for f in data.read("GEBAEUDEINFOOGD"):
        year = f.tags.get("BAUJAHR")
        if year and 1100 < int(year) <= 2026 and f.shape.geom_type == "Point":
            points.append(f.shape)
            years.append(int(year))
    return np.array(points, dtype=object), np.array(years)


def _from_neighbours(starts: np.ndarray, spots: np.ndarray) -> None:
    """Houses without a year take one from the houses around them."""
    known = np.flatnonzero(starts > 0)
    open_ = np.flatnonzero(starts == 0)
    if not len(open_) or not len(known):
        starts[open_] = UNKNOWN
        return
    away, near = cKDTree(spots[known]).query(spots[open_], k=min(6, len(known)))
    middle = np.median(starts[known][near], axis=1)
    starts[open_] = np.where(away[:, 0] < 150, middle, UNKNOWN).astype(int)


def _look(house: House, rng: np.random.Generator) -> tuple[str, str, float]:
    """A kind, how its roof is, and its height where nobody measured it."""
    area, year, use, kind = house.shape.area, house.start, house.tags["building"], house.type
    home = use in today.HOUSES or kind in VILLAS or (kind in ESTATES and area < 220)
    height = house.height or (7.5 if home or area < 120 else 9.5 if use in today.HALLS or kind in WORKS else 14.0) + float(rng.uniform(-1, 1))
    central = np.hypot(house.x, house.y) < 1300
    if use in today.CHURCHES or kind in CHURCHES:
        return "church", "sloped", max(height, 9)
    if (use in ("industrial", "warehouse", "hangar", "greenhouse", "retail") or kind in WORKS) and height < 16 and year > 1840:
        return "hall", "flat", height
    if height < 3.6:
        return "hall", "flat", height
    if height > 45 and year > 1955:
        return ("glass" if rng.random() < 0.6 or year >= 1985 else "slab"), "flat", height
    if year < 1849:
        if kind in FARMHOUSES or (home and not central):
            return "biedermeier", "sloped", height
        return ("palazzo" if kind in PALACES or (central and area > 700) else "biedermeier"), "sloped", height
    if year < 1919:
        if home:
            return "villa", "sloped", height
        return ("gruenderzeit" if height > 9 or central else "biedermeier"), "sloped" if rng.random() < 0.85 else "steep", height
    if year < 1946:
        if home:
            return ("villa" if kind in VILLAS or rng.random() < 0.5 else "semi"), "sloped", height
        return ("gemeindebau" if kind in COUNCIL or kind in ESTATES or rng.random() < 0.45 else "flats"), "sloped" if rng.random() < 0.8 else "flat", height
    if home and height < 11.5:
        return ("villa" if rng.random() < 0.6 else "semi"), "sloped" if year < 1990 or rng.random() < 0.6 else "flat", height
    if year < 1977:
        return ("slab" if height > 22 else "flats"), "flat" if height > 16 or rng.random() < 0.5 else "sloped", height
    if year > 1985 and height > 18 and rng.random() < 0.35:
        return "glass", "flat", height
    return ("flats" if rng.random() < 0.7 else "slab"), "flat" if rng.random() < 0.8 else "sloped", height


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today."""
    looks = [_look(h, today.dice(h.name + "look")) for h in found]
    out = []
    for group in _joined(found, [(("victorian" if kind in ("villa", "semi") else kind), roof, height) for kind, roof, height in looks]):
        first = found[group[0]]
        kind, roof, _ = looks[group[0]]
        height = float(np.median([looks[i][2] for i in group]))
        far = np.hypot(first.x, first.y) > MIDDLE
        for outline in _outline([found[i].shape for i in group], far=far):
            out.append(_drawn(outline, kind, roof, height, first))
    return out


def _drawn(outline: shapely.Polygon, kind: str, roof: str, height: float, house: House) -> Building:
    building = Building(outline, kind, height, house.start, place.NOW, seed=int(today.dice(house.name).integers(1, 32000)))
    if roof == "sloped":
        building = roofed(building, 1.1 if kind == "church" else 0.75)
    elif roof == "steep":
        building = roofed(building, 1.0)
    # Heights reach to the top of the roof.
    building.height = max(building.height - building.rise * 0.9, 2.6)
    return building

