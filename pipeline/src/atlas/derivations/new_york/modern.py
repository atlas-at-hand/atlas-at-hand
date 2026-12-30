"""Today's buildings around New York, with the years they were built.

In the five boroughs every building is the city's own outline (nyc_buildings), with the year it was finished and the
height of its roof. The years of buildings before 2002 come from the tax roll and are often round, so a year that ends
in 0 or 5 is spread over the years around it, and 1899 to 1901, which stand for "old", over the years since the town
reached the place. Across the Hudson, in Jersey City, Hoboken and Bayonne, the outlines are OpenStreetMap's; they take
their year from the hand-drawn growth of the towns or from satellites (city/built.py), and their height from the map or
from the mean of their hectare.

Small houses that touch, are alike and stand far from the middle are joined into rows, as London's are, which keeps the
city's folder small.
"""

from __future__ import annotations

import gc
import multiprocessing
import pickle
import zlib
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations import city, common
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import box_around
from atlas.derivations.new_york.growth import Growth
from atlas.importers import nyc_buildings
from atlas.importers.osm import Feature

# Houses this far from the middle that touch and are alike become one row of at most JOINED square metres, and beyond
# OUTER of at most JOINED_OUTER.
MIDDLE, JOINED = 4200.0, 1400.0
OUTER, JOINED_OUTER = 7000.0, 2400.0
# Smaller outlines are sheds.
SMALLEST = 18.0


@dataclass
class House:
    name: str
    shape: shapely.Polygon
    x: float
    y: float
    start: int
    # Metres from the ground to the roof, or 0 where nobody measured it.
    height: float
    # From the city's own register; outlines across the Hudson are not.
    city_register: bool
    tags: dict


def registered(data_dir: Path) -> list[nyc_buildings.Row]:
    """The city's outlines around the middle, on the plane, one row for each part, cleaned. Reading the 22 tables takes a
    minute and cleaning the outlines another, so they are kept in data/derived."""
    lock = city.lock(nyc_buildings.SOURCE_ID)
    key = zlib.crc32(("2" + "".join(f.sha256 for f in lock.files)).encode())
    kept = data_dir / "derived" / f"{place.here().id}-buildings-{key:08x}.pickle"
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    window = shapely.box(lon[0], lat[0], lon[1], lat[1])
    rows = []
    for r in nyc_buildings.read(lock, data_dir):
        if not window.intersects(r.shape):
            continue
        for shape in place.polygons(place.plane(r.shape)):
            middle = shape.centroid
            if shape.area < SMALLEST or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985:
                continue
            outline = clean(shape, 0.45)
            if outline is not None and outline.area >= SMALLEST:
                rows.append(nyc_buildings.Row(r.bin, outline, r.year, r.height, r.kind, r.name))
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(pickle.dumps(rows))
    return rows


def _spread(year: int, rng: np.random.Generator, reached: int | None) -> int:
    """A year of the tax roll, spread over those it may stand for."""
    if 1899 <= year <= 1901:
        # The roll's word for an old house whose year is not known. Most such houses of Manhattan and Brooklyn went up
        # after 1850, and where the town came later they went up with it.
        if reached is not None and reached >= 1895:
            return reached + int(rng.integers(0, 10))
        first = max(reached or 1840, 1840)
        return int(first + (1901 - first) * rng.beta(2.2, 1.2))
    if year < 2002 and year % 5 == 0:
        return year + int(rng.integers(-4, 5))
    return year


def houses(data_dir: Path, jersey: list[Feature], growth: Growth) -> list[House]:
    """Every building of today: the city's own in the five boroughs, and OpenStreetMap's across the Hudson."""
    out = []
    for i, row in enumerate(registered(data_dir)):
        middle = row.shape.centroid
        name = f"{row.bin}.{i}"
        rng = today.dice(name)
        year = _spread(row.year, rng, growth.year(middle)) if row.year else 0
        out.append(House(name, row.shape, middle.x, middle.y, year, row.height or 0.0, True, {"name": row.name}))
    across = [o for o in today.outlines(jersey, set()) if o.tags["building"] not in today.SMALL and o.shape.area >= SMALLEST]
    if across:
        x, y = np.array([[o.middle.x, o.middle.y] for o in across]).T
        seen = built.years(built.shares(data_dir, x, y), np.array([today.dice(o.name).random() for o in across]))
        mean = built.heights(data_dir, x, y)
        for outline, drawn, usual in zip(across, seen.tolist(), mean.tolist(), strict=True):
            rng = today.dice(outline.name)
            year = today.started(outline.tags, rng) or growth.year(outline.middle) or drawn
            if year < 1950 and growth.year(outline.middle) is None:
                year = drawn
            height = today.number(outline.tags.get("height")) or (today.number(outline.tags.get("building:levels")) or 0) * 3.1
            if not height and usual > 0:
                height = float(np.clip(usual * rng.uniform(0.7, 1.3), 4, 30))
            out.append(House(outline.name, outline.shape, outline.middle.x, outline.middle.y, int(year), float(height), False, outline.tags))
    _from_neighbours(out)
    return out


def _from_neighbours(found: list[House]) -> None:
    """Houses without a year or a height take the median of the six nearest that have one."""
    spots = np.array([[h.x, h.y] for h in found])
    for field in ("start", "height"):
        values = np.array([getattr(h, field) for h in found], float)
        known, missing = np.flatnonzero(values > 0), np.flatnonzero(values <= 0)
        if not len(missing):
            continue
        _, near = cKDTree(spots[known]).query(spots[missing], k=6)
        for i, value in zip(missing.tolist(), np.median(values[known][near], axis=1).tolist(), strict=True):
            setattr(found[i], field, int(value) if field == "start" else float(value))


def look(house: House, rng: np.random.Generator) -> tuple[str, str]:
    """A kind and whether the roof slopes."""
    area, year, height = house.shape.area, house.start, house.height
    far = np.hypot(house.x, house.y) > MIDDLE
    if height < 3.6:
        return "hall", "flat"
    if area > 1800 and height < 16:
        return "hall", "flat"
    if year < 1840:
        # The brick row houses of the Federal style, with dormers in a roof of slate.
        return "georgian", "sloped" if height < 13 else "flat"
    if height <= 13 and area < 220 and far:
        # Wooden houses with porches and pitched roofs in the outer boroughs, or the brick and brownstone rows.
        return ("semi", "sloped") if year >= 1905 and rng.random() < 0.6 else ("victorian", "flat")
    if year < 1900 and height <= 19:
        # Brownstones and the row houses of brick.
        return "victorian", "flat"
    if year < 1945:
        if height > 30:
            # The offices and lofts of stone and of brick before the war.
            return ("portland" if rng.random() < 0.65 else "council"), "flat"
        # Tenements and apartment houses of brick.
        return "council", "flat"
    if height > 45:
        if year < 1980 and rng.random() < 0.45:
            # The public housing of brick and the slabs of the 1960s.
            return ("council" if year < 1970 else "slab"), "flat"
        return "glass", "flat"
    if height <= 11 and area < 260:
        return "semi", "sloped" if rng.random() < 0.7 else "flat"
    if year < 1975:
        return ("council" if rng.random() < 0.6 else "slab"), "flat"
    return ("flats" if height < 30 or rng.random() < 0.6 else "glass"), "flat"


# Styles whose houses stand wall to wall.
ROWS = frozenset({"georgian", "victorian", "semi", "council", "flats"})


def buildings(found: list[House], look: Callable[[House, np.random.Generator], tuple[str, str]] = look, rows: frozenset[str] = ROWS,
              largest: tuple[float, float] = (JOINED, JOINED_OUTER)) -> list[Building]:
    """Everything that stands today, with the rows far out joined. Workers share the houses without copying them. Another
    city gives its own `look`, the styles of its `rows` and the `largest` row far out and beyond OUTER."""
    _SHARED["found"], _SHARED["look"] = found, look
    gc.freeze()
    try:
        with _pool() as pool:
            looks = [one for part in pool.map(_looks, _slices(len(found))) for one in part]
        _SHARED["looks"] = looks
        groups = _joined(found, looks, rows, largest)
        _SHARED["groups"] = groups
        with _pool() as pool:
            return [one for part in pool.map(_drawn_groups, _slices(len(groups))) for one in part]
    finally:
        gc.unfreeze()
        _SHARED.clear()


# What the workers of `buildings` share.
_SHARED: dict = {}


def _pool() -> ProcessPoolExecutor:
    return ProcessPoolExecutor(common.worker_count(), mp_context=multiprocessing.get_context("fork"))


def _slices(count: int, size: int = 8000) -> list[range]:
    return [range(i, min(i + size, count)) for i in range(0, count, size)]


def _looks(part: range) -> list[tuple[str, str]]:
    found, look = _SHARED["found"], _SHARED["look"]
    return [look(found[i], today.dice(found[i].name + "look")) for i in part]


def _drawn_groups(part: range) -> list[Building]:
    found, looks, groups = _SHARED["found"], _SHARED["looks"], _SHARED["groups"]
    out = []
    for group in (groups[i] for i in part):
        first = found[group[0]]
        kind, roof = looks[group[0]]
        height = float(np.median([found[i].height for i in group])) if len(group) > 1 else first.height
        far = np.hypot(first.x, first.y) > MIDDLE
        for outline in _outline([found[i].shape for i in group], far=far):
            out.append(drawn(outline, kind, roof, height, first.start, first.name))
    return out


def drawn(outline: shapely.Polygon, kind: str, roof: str, height: float, start: int, name: str, end: int = place.NOW) -> Building:
    building = Building(outline, kind, height, start, end, seed=int(today.dice(name).integers(1, 32000)))
    if roof == "sloped":
        building = roofed(building, 0.75)
        # Heights reach to the top of the roof.
        building.height = max(building.height - building.rise * 0.9, 2.6)
    return building


def _joined(found: list[House], looks: list[tuple[str, str]], rows: frozenset[str] = ROWS, largest: tuple[float, float] = (JOINED, JOINED_OUTER)) -> list[list[int]]:
    """Houses far out that touch and are alike, as groups. Every other house is a group of its own."""
    shapes = np.array([h.shape for h in found], dtype=object)
    reach = np.array([np.hypot(h.x, h.y) for h in found])
    can = np.array([r > MIDDLE and h.shape.area < (450 if r > OUTER else 300) and look[0] in rows
                    for h, look, r in zip(found, looks, reach.tolist(), strict=True)])
    # Beyond OUTER the decade does not matter: the roll's years of one row differ by chance.
    alike = np.array([zlib.crc32(f"{look[0]}{look[1]}{h.start // 15 if r <= OUTER else ''}".encode())
                      for h, look, r in zip(found, looks, reach.tolist(), strict=True)])
    tall = np.array([h.height for h in found])
    spots = np.flatnonzero(can)
    a, b = shapely.STRtree(shapes[spots]).query(shapes[spots], predicate="dwithin", distance=0.4)
    a, b = spots[a], spots[b]
    keep = (a < b) & (alike[a] == alike[b]) & (np.abs(tall[a] - tall[b]) < np.where(reach[a] > OUTER, 4.0, 2.5))
    parent = list(range(len(found)))
    size = shapely.area(shapes).tolist()

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, j in zip(a[keep].tolist(), b[keep].tolist(), strict=True):
        i, j = root(i), root(j)
        if i != j and size[i] + size[j] < largest[1 if reach[i] > OUTER else 0]:
            parent[j] = i
            size[i] += size[j]
    groups: dict[int, list[int]] = {}
    for i in range(len(found)):
        groups.setdefault(root(i), []).append(i)
    return list(groups.values())


def _outline(shapes: list[shapely.Polygon], far: bool) -> list[shapely.Polygon]:
    """One outline for a row of houses. Far out it is a plain rectangle where that comes close."""
    if len(shapes) == 1:
        if not far or len(shapes[0].exterior.coords) <= 5:
            # Already clean, or already four corners.
            return shapes
        parts = shapes
    else:
        parts = place.polygons(shapely.union_all(shapely.buffer(shapes, 0.35, join_style="mitre")).buffer(-0.35, join_style="mitre"))
    out = []
    for part in parts:
        if part.area < SMALLEST:
            continue
        if far and part.area < JOINED_OUTER * 1.2:
            box = shapely.Polygon(box_around(part))
            if part.area > 0.78 * box.area:
                part = shapely.affinity.scale(box, *(2 * [float(np.sqrt(part.area / box.area))]))
        outline = clean(part, 1.2 if far else 0.45)
        if outline is not None and outline.area > SMALLEST:
            out.append(outline)
    return out
