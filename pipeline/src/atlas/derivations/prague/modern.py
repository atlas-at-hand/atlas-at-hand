"""Today's buildings of Prague: outlines from OpenStreetMap, with the period and floors of IPR Praha.

The institute dates each building by the oldest map on which its outline shows, from the stable cadastre of 1842 to
2020, and counts the floors of its main parts. A year within the period is drawn at random, unless OpenStreetMap gives
one. A building that shows already in 1842 is `old`: fabric.py gives it the years before. Outside the city, in Central
Bohemia, the years come from satellites (city/built.py) and the heights from OpenStreetMap or a guess.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, mansard, roofed
from atlas.derivations.london.modern import _joined, _outline
from atlas.derivations.prague.ipr import Ipr
from atlas.importers import ipr_praha

# Sheds and garages are left out: square metres in the middle and beyond it, and where the middle ends in metres.
SMALLEST, MIDDLE = (24, 45), 3500
# A year for a house of which nothing is known.
UNKNOWN = 1965
NAVE = 18.0
# The stable cadastre: what shows on it stood by then.
SURVEYED = 1842
# Metres of a floor in a house before 1842, of one after it, and of the ground floor beyond them.
STOREY, LATER_STOREY, GROUND = 3.6, 3.15, 1.0


@dataclass
class House:
    name: str
    tags: dict[str, str]
    shape: shapely.Polygon
    x: float
    y: float
    start: int
    # Metres to the eaves, or 0 where nobody counted its floors.
    height: float
    # Floors in the roof or stepped back above the eaves.
    above: int
    # The shape of its roof (ipr_praha.SLOPED and so on), or 0.
    roof: int
    # Whether it shows on the stable cadastre of 1842.
    old: bool


def _largest(a: np.ndarray, b: np.ndarray, share: np.ndarray, count: int) -> np.ndarray:
    """For each of `count` outlines `a`, the part `b` that covers the most of it, or -1."""
    out, order = np.full(count, -1), np.argsort(share)
    out[a[order]] = b[order]
    return out


def _parts(shapes: np.ndarray, parts: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The parts of the institute that belong to each outline: those of which a point inside lies in it, with the share
    of the outline that each covers. An outline that holds none takes the part that holds a point inside it."""
    b, a = shapely.STRtree(shapes).query(shapely.point_on_surface(parts), predicate="within")
    share = shapely.area(parts[b]) / np.maximum(shapely.area(shapes[a]), 1)
    alone = np.setdiff1d(np.arange(len(shapes)), a)
    i, j = shapely.STRtree(parts).query(shapely.point_on_surface(shapes[alone]), predicate="within")
    return np.r_[a, alone[i]], np.r_[b, j], np.r_[share, np.ones(len(i))]


def houses(features: list, taken: set[str], ipr: Ipr, data_dir: Path, growth: dict[int, shapely.Geometry]) -> list[House]:
    """Today's houses. Where the institute has none, outside the city, the satellites give the years."""
    found = [o for o in today.outlines(features, taken) if o.tags["building"] not in today.SMALL and o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > MIDDLE)]]
    shapes = np.array([o.shape for o in found], dtype=object)
    spots = shapely.get_coordinates(shapely.centroid(shapes))
    dated, spans = ipr.ages()
    a, b, share = _parts(shapes, dated)
    period = _largest(a, b, share, len(found))
    parts, floors, roofs = ipr.floors()
    a, b, share = _parts(shapes, parts)
    # The eaves of an outline are those of its highest part that covers a third of it, else of its largest part.
    eaves = floors[:, 0] * LATER_STOREY + GROUND
    tall = np.where(share > 0.33, eaves[b], 0)
    top = np.zeros(len(found))
    np.maximum.at(top, a, tall)
    main = _largest(a, b, share, len(found))
    top = np.where((top == 0) & (main >= 0), eaves[np.maximum(main, 0)], top)
    unknown = period < 0
    starts = np.zeros(len(found), int)
    if unknown.any():
        out = np.flatnonzero(unknown)
        starts[out] = built.years(built.shares(data_dir, *spots[out].T), np.array([today.dice(found[i].name + "year").random() for i in out]))
    early = growth[1840]
    shapely.prepare(early)
    in_1840 = shapely.contains_xy(early, *spots.T)
    old = np.zeros(len(found), bool)
    for i, outline in enumerate(found):
        if unknown[i]:
            continue
        rng = today.dice(outline.name)
        first, last = spans[period[i]]
        # A building known only to be older than a year was there in 1842 if the town was.
        if first == 0 and (last == SURVEYED or in_1840[i]):
            old[i] = True
            continue
        year = today.started(outline.tags, rng)
        if year is None or not (first or SURVEYED) - 2 <= year <= last + 2:
            year = int(rng.integers(max(first, SURVEYED + 1), last + 1))
        starts[i] = year
    starts[old] = SURVEYED
    out = []
    for i, outline in enumerate(found):
        storeys = floors[main[i], 0] if main[i] >= 0 else 0
        height = top[i]
        if old[i] and storeys:
            height = storeys * STOREY + GROUND
        if not height:
            height = today.number(outline.tags.get("height")) or (today.number(outline.tags.get("building:levels")) or 0) * LATER_STOREY + GROUND
        height = min(height, NAVE) if outline.tags["building"] in today.CHURCHES else height
        above = int(floors[main[i], 1]) if main[i] >= 0 else 0
        roof = int(roofs[main[i]]) if main[i] >= 0 else 0
        out.append(House(outline.name, outline.tags, outline.shape, *spots[i].tolist(), int(starts[i]), height if height > 2.5 else 0.0, above, roof, bool(old[i])))
    return out


def _look(house: House, rng: np.random.Generator) -> tuple[str, str, float]:
    """A kind, how its roof is, and its height where nobody counted its floors."""
    area, year, use = house.shape.area, house.start, house.tags["building"]
    home = use in today.HOUSES
    height = house.height or (6.5 if home or area < 120 else 9.5 if use in today.HALLS else 13.0) + float(rng.uniform(-1, 1))
    flat = house.roof == ipr_praha.FLAT or (house.roof == 0 and year > 1950 and rng.random() < 0.7)
    roof = "flat" if flat else "steep" if house.above > 0 and height > 9 else "sloped"
    central = np.hypot(house.x, house.y) < 1800
    if use in today.CHURCHES:
        return "church", "sloped", max(height, 9)
    if (use in ("industrial", "warehouse", "hangar", "greenhouse", "retail", "commercial") and height < 16 and year > 1840) or height < 3.6:
        return "hall", "flat" if flat or year > 1920 else "sloped", height
    if house.old:
        if central and (area > 700 or use in ("palace", "public", "government")):
            return "palazzo", roof, height
        return "biedermeier", roof, height
    if height > 45 and year > 1960:
        return ("glass" if year >= 1990 or rng.random() < 0.5 else "slab"), "flat", height
    if year < 1919:
        if home and height < 11:
            return "villa", roof, height
        return ("gruenderzeit" if height > 9 or central else "biedermeier"), roof, height
    if year < 1946:
        if home:
            return ("villa" if rng.random() < 0.6 else "semi"), roof, height
        return ("gemeindebau" if roof != "flat" else "flats"), roof, height
    if home and height < 11.5:
        return ("villa" if rng.random() < 0.6 else "semi"), roof, height
    if year < 1959:
        return ("stalinka" if height > 14 and not flat else "flats"), roof, height
    if year < 1991:
        return ("panel" if height > 11 and flat else "slab" if height > 22 else "flats"), roof, height
    if year > 1995 and height > 20 and rng.random() < 0.35:
        return "glass", "flat", height
    return ("flats" if rng.random() < 0.75 else "slab"), roof, height


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today, the houses of 1842 as they are now."""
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


def _drawn(outline: shapely.Polygon, kind: str, roof: str, eaves: float, house: House) -> Building:
    building = Building(outline, kind, eaves, house.start, place.NOW, seed=int(today.dice(house.name).integers(1, 32000)))
    if roof == "sloped":
        building = roofed(building, 1.1 if kind == "church" else 0.8)
    elif roof == "steep":
        building = mansard(building, 2.2, 3.6) if eaves > 8 else roofed(building, 1.0)
        if building.roof == 0:
            building = roofed(building, 1.0)
    # The institute counts floors to the eaves, and the roof rises over them.
    return building


def from_neighbours(found: list[House]) -> None:
    """Houses without a year take one from the houses around them."""
    starts = np.array([h.start for h in found])
    spots = np.array([[h.x, h.y] for h in found])
    known, open_ = np.flatnonzero(starts > 0), np.flatnonzero(starts == 0)
    if not len(open_):
        return
    away, near = cKDTree(spots[known]).query(spots[open_], k=min(6, len(known)))
    middle = np.median(starts[known][near], axis=1)
    for i, year in zip(open_.tolist(), np.where(away[:, 0] < 150, middle, UNKNOWN).astype(int).tolist(), strict=True):
        found[i].start = year
