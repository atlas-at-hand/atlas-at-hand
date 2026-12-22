"""Today's buildings of Bruges with the years they were built, how high they stand, and what stood on their lots before.

Outlines come from OpenStreetMap, whose outlines in Flanders are those of the government's map GRB. Heights and the slope
of the roofs come from the height model of Flanders: its surface with roofs less its bare ground, inside each outline.

Years come from the inventory of built heritage, which dates listed buildings to a century or a part of one, and often a
core and a later front apart. Such a house is drawn twice on the same outline, first with its core and then with its
front. The other houses of the old town are mostly plain ones of the 19th and 20th century, so they take a year from a
share of each age (OLD_TOWN) or from a listed house nearby. In the first suburbs a house takes a year from the outlines in
geography.yaml, and beyond them from the satellites that saw the ground being built on (city/built.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.warp import transform
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.bruges.ground_dhmv import HIGH, LOW
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, dice, number, started
from atlas.fetch import raw_path
from atlas.importers import dhmv, onroerend_erfgoed

# Outside this many metres from the old town, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((2_300, 0.45, 22), (6_000, 1.1, 48), (99_000, 1.9, 70))
MIDDLE = (51.2085, 3.2262)
# The first year with new streets outside the gates.
SUBURBS = 1850
# When the houses of the old town that nobody listed were built: the share of each span of years.
OLD_TOWN = ((0.30, None), (0.14, (1700, 1800)), (0.33, (1800, 1914)), (0.23, (1920, 2005)))
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 40
# A listed building larger than this many times an outline is a block or a street, and says nothing of one house.
BLOCK = 4.0
NAVE = 18.0


@dataclass
class House:
    name: str
    tags: dict[str, str]
    shape: shapely.Polygon
    x: float
    y: float
    # The first year of each of its forms, the oldest first.
    starts: list[int] = field(default_factory=list)
    # Metres from the ground to the top of the roof and to its lower parts, or 0 where nobody measured them.
    top: float = 0.0
    low: float = 0.0
    # When the town reached the place, or None in the country.
    reached: int | None = None

    @property
    def start(self) -> int:
        return self.starts[0]


def outlines(features: list, taken: set[str]) -> list[House]:
    """Today's buildings of OpenStreetMap, simpler the farther they are from the old town."""
    mx, my = place.spot(MIDDLE)
    out = []
    for row in today.outlines(features, taken):
        far = np.hypot(row.middle.x - mx, row.middle.y - my)
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        if row.tags["building"] in SMALL and row.shape.area < 90:
            continue
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(House(row.name, row.tags, shape, row.middle.x, row.middle.y))
    return out


def measure(found: list[House], data_dir: Path) -> None:
    """The heights of the roofs, from the surface every 2 metres in the old town and every 5 metres beyond it."""
    find = dhmv.paths(city.lock(dhmv.SOURCE_ID), data_dir)
    bare, at = dhmv.GROUND.read(find)
    counts = np.array([len(shapely.get_coordinates(h.shape.exterior)) for h in found])
    points = np.concatenate([shapely.get_coordinates(h.shape.exterior) for h in found])
    lon, lat = place.to_globe(points[:, 0], points[:, 1])
    east, north = (np.array(v) for v in transform("EPSG:4326", dhmv.CRS, lon, lat))
    rings = np.split(np.column_stack([east, north]), np.cumsum(counts)[:-1])
    shapes = [shapely.Polygon(r) for r in rings]
    for squares in (dhmv.SURFACE, dhmv.OLD_TOWN):
        surface, where = squares.read(find)
        cells = np.zeros(surface.shape, np.int32)
        side = squares.side * squares.count
        window = shapely.box(squares.west, squares.south, squares.west + side, squares.south + side)
        inside = [(s, i + 1) for i, s in enumerate(shapes) if window.contains(s)]
        rasterize(inside, out=cells, transform=where)
        rows, columns = np.nonzero(cells)
        x, y = where.c + (columns + 0.5) * where.a, where.f + (rows + 0.5) * where.e
        ground = bare[((y - at.f) / at.e).astype(int), ((x - at.c) / at.a).astype(int)]
        heights, owner = surface[rows, columns] - ground, cells[rows, columns] - 1
        good = np.isfinite(heights) & (heights > 1.5) & (heights < 130) & (ground > LOW) & (ground < HIGH)
        heights, owner = heights[good], owner[good]
        order = np.lexsort((heights, owner))
        heights, owner = heights[order], owner[order]
        who, first, many = np.unique(owner, return_index=True, return_counts=True)
        for i, a, n in zip(who.tolist(), first.tolist(), many.tolist(), strict=True):
            row = heights[a:a + n]
            found[i].top, found[i].low = float(row[min(n - 1, int(n * 0.93))]), float(row[int(n * 0.2)])


def date(found: list[House], data_dir: Path, geography: dict, seed: int = 1562) -> None:
    """The years of every house."""
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=60)
    old = prep(place.area(geography["growth"][5]["areas"][0]).buffer(60))
    lock = city.lock(onroerend_erfgoed.SOURCE_ID)
    listed = onroerend_erfgoed.buildings(*(raw_path(data_dir, lock.get(n).sha256) for n in ("outlines.geojson", "dates.json")))
    areas = [place.plane(shape) for _, _, shape, spans in listed if spans]
    spans = [s for *_, s in listed if s]
    tree = shapely.STRtree(areas)
    middles = shapely.points([[h.x, h.y] for h in found])
    known: dict[int, list[tuple[int, int]]] = {}
    for i, j in tree.query(middles, predicate="within").T.tolist():
        if areas[j].area < BLOCK * max(found[i].shape.area, 60) and (i not in known or len(spans[j]) > len(known[i])):
            known[i] = spans[j]
    spots = np.array([[h.x, h.y] for h in found])
    shares = built.shares(data_dir, spots[:, 0], spots[:, 1])
    dices = [dice(h.name) for h in found]
    seen = built.years(shares, np.array([d.random() for d in dices]))
    near = cKDTree(spots[list(known)]) if known else None
    numbers = list(known)
    for i, (house, rng) in enumerate(zip(found, dices, strict=True)):
        house.reached = growth.year(shapely.Point(rng.normal(house.x, RAGGED), rng.normal(house.y, RAGGED)))
        within = old.contains(middles[i])
        if within and house.reached is None or house.reached and within and house.reached > SUBURBS:
            house.reached = 1300
        if exact := started(house.tags, rng):
            house.starts = [exact]
        elif i in known:
            house.starts = _years(known[i], rng)
        elif within:
            throw, k = rng.random(), 0
            while k < len(OLD_TOWN) - 1 and throw > OLD_TOWN[k][0]:
                throw, k = throw - OLD_TOWN[k][0], k + 1
            if OLD_TOWN[k][1] is None:
                _, others = near.query(spots[i], k=min(8, len(numbers)))
                house.starts = _years(known[numbers[int(rng.choice(others))]], rng)
            else:
                house.starts = [int(rng.integers(*OLD_TOWN[k][1]))]
        elif house.reached and house.reached > SUBURBS and rng.random() < 0.7:
            house.starts = [house.reached + int(rng.integers(0, 6))]
        elif house.tags["building"] in ("farm", "barn") and rng.random() < 0.6:
            house.starts = [int(rng.integers(1700, 1930))]
        else:
            house.starts = [int(seen[i])]


def _years(spans: list[tuple[int, int]], rng: np.random.Generator) -> list[int]:
    """A year in the first span of a listed building and one in the last, if they are far enough apart to show."""
    first, last = (int(rng.integers(a, b)) for a, b in (spans[0], spans[-1]))
    # A core from before the 15th century is a cellar or a wall of a house that has been built anew.
    first = max(first, int(rng.integers(1420, 1500))) if len(spans) > 1 else first
    return [first, last] if last - first > 60 else [max(first, last) if len(spans) > 1 else first]


def look(house: House, year: int, rng: np.random.Generator, old: bool) -> tuple[str, bool]:
    """The style of a house of a year, and whether its roof slopes."""
    area, use, top = house.shape.area, house.tags["building"], house.top or 7.5
    # In the narrow streets a yard or a lower wing hides much of a slope from the laser, so only large new blocks are flat there.
    if old:
        sloped = year < 1930 or area < 350
    else:
        sloped = house.top - house.low > 1.6 if house.top and area > 45 else year < 1920 or use in HOUSES
    if use in CHURCHES:
        return "church", True
    if top < 3.4 or (use in HALLS and year > 1870):
        return "hall", use in ("barn", "stable", "farm_auxiliary") or (sloped and area < 900)
    if use in ("farm", "barn") or (not old and year < 1860):
        return "danish_brick", True
    if top > 30 and year > 1960:
        return "slab" if rng.random() < 0.7 else "glass", False
    if old:
        # Fronts of stepped brick until about 1750, then plaster and cornices, and brick in the old manner again from
        # the 1870s, when the town began to restore itself.
        manner = 0.95 if year < 1700 else 0.55 if year < 1770 else 0.14 if year < 1870 else 0.5 if year < 1945 else 0.42
        if rng.random() < manner:
            return "flemish", True
        return ("plastered" if year < 1945 else "danish_brick" if area < 260 else "flats"), sloped or year < 1900
    if year < 1945:
        return ("victorian" if area < 160 and rng.random() < 0.6 else "danish_brick"), True
    if use in HOUSES or area < 260:
        return ("semi" if rng.random() < 0.45 else "danish_brick" if rng.random() < 0.7 else "villa"), sloped
    return "flats" if top < 22 else "slab", sloped and top < 14


def drawn(house: House, year: int, end: int, rng: np.random.Generator, old: bool, white: bool = False) -> Building:
    kind, sloped = look(house, year, rng, old)
    if white and kind in ("flemish", "plastered", "danish_brick"):
        kind, sloped = "whitewashed", True
    levels = number(house.tags.get("building:levels"))
    height = house.top or (levels * 3.1 + 2.0 if levels and levels < 30 else 0) or float(rng.uniform(8, 11.5) if old else rng.uniform(6, 8.5))
    if kind == "church":
        height = min(height, NAVE)
    building = Building(house.shape, kind, height, year, end, seed=int(rng.integers(1, 32000)))
    if sloped:
        building = roofed(building, 1.25 if kind in ("flemish", "church", "whitewashed") else 0.85)
    building.height = max(building.height - building.rise * 0.9, 2.6)
    return building


def buildings(found: list[House], geography: dict) -> list[Building]:
    """Everything that stands today, each house once for each of its forms."""
    old = prep(place.area(geography["growth"][5]["areas"][0]).buffer(60))
    # The houses of the Beguinage are limewashed.
    white = prep(place.area(geography["white"]))
    out = []
    for house in found:
        at = shapely.Point(house.x, house.y)
        rng, within = dice(house.name + "look"), old.contains(at)
        ends = [*house.starts[1:], place.NOW]
        out += [drawn(house, year, end, rng, within, white.contains(at)) for year, end in zip(house.starts, ends, strict=True) if end - year > 5 or end == place.NOW]
    return out
