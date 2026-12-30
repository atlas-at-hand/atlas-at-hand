"""The bay, the rivers, the canals and the moats of Edo and Tokyo through time.

Today's outlines are OpenStreetMap's. content/tokyo/geography.yaml holds the land won from the bay (`fills`), the forts
that stood in it for a time (`islands`), and the waters that were dug, each with the year it first held water and, for
those that are gone, the year it was filled (`dug`).
"""

from __future__ import annotations

import gc
import multiprocessing
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations import common
from atlas.derivations.city import ground, place, shores
from atlas.derivations.city.buildings import Building
from atlas.importers.osm import Feature

# The pictures of the water until each of these years. After the last one the map draws today's.
AGES = (1000, 1592, 1606, 1620, 1640, 1659, 1700, 1760, 1854, 1892, 1913, 1925, 1940, 1960, 1975, 1990, 2000)


def _is_water(feature: Feature) -> bool:
    return feature.tags.get("natural") == "water" and feature.shape.geom_type.endswith("Polygon")


def today(features: list[Feature], inland: list[BaseGeometry], heights: ground.Ground) -> tuple[BaseGeometry, BaseGeometry]:
    """The sea with the river mouths, and all of today's water."""
    sea = shores.sea(features, inland, heights)
    # Half a metre off the outlines does not show, and leaves a tenth of their points.
    return sea, shapely.union_all([sea, *inland]).buffer(1).buffer(-1).simplify(0.5)


def waters(features: list[Feature], geography: dict, water: BaseGeometry, ages: tuple[int, ...] = AGES, older: list[tuple[int, BaseGeometry]] | None = None) -> shores.Waters:
    """Today's water and the water until each of `ages`, by default Tokyo's. Amsterdam's derivation uses it too.

    `older` holds more land that was water until a year, made by other means than the hand-drawn `fills`. A water with
    `spans` instead of `from` lay open between each pair of years. OpenStreetMap's waters go by name, or by their id."""
    known: dict[str, list[BaseGeometry]] = {}
    for f in features:
        if _is_water(f):
            shape = shapely.make_valid(place.plane(f.shape))
            for name in {f.tags.get("name"), f.id} - {None}:
                known.setdefault(name, []).append(shape)
    shapely.prepare(water)
    later, gone = [], []
    for entry in geography["dug"]:
        spans = [(place.year(a), place.year(b)) for a, b in entry["spans"]] if "spans" in entry else [(place.year(entry["from"]), place.NOW)]
        start = spans[0][0]
        if "points" in entry:
            gone.append((start, place.year(entry["to"]), place.line(entry["points"]).buffer(entry["width"] / 2, cap_style="flat")))
            continue
        shapes = []
        for name in entry.get("osm", []):
            if name not in known:
                raise ValueError(f"OpenStreetMap has no water {name}")
            shapes += known[name]
        shape = shapely.union_all(shapes)
        if "within" in entry:
            shape = shape.intersection(place.area(entry["within"]))
        if "along" in entry:
            shape = shapely.union_all([shape, water.intersection(place.line(entry["along"]).buffer(entry["reach"]))])
        later.append((spans, shape.buffer(2)))
    # Only the hand-drawn parts get their corners rounded: today's outlines are fine enough.
    fills = [(made, _round(shape)) for made, shape in won(geography)]
    # Where a canal of later times reaches into land won from the bay, the bay was there before it. Where the bay became
    # land long before, as in the older shores of Osaka, that land lay dry until the canal was dug, and a river of old times
    # that ran where it is now was there.
    if older:
        fills += older
    else:
        bay = shapely.union_all([shape for _, shape in fills])
        later = [(spans, shape.difference(bay)) for spans, shape in later]
    gone = [(start, end, _round(shape)) for start, end, shape in gone]
    islands = [(place.year(i["from"]), place.year(i["to"]), _drawn(i)) for i in geography.get("islands", [])]
    # Each age is a few large unions, so they are made side by side.
    _AGES.update(water=water, fills=fills, gone=gone, later=later, islands=islands, crossing=bool(older))
    try:
        gc.freeze()
        with ProcessPoolExecutor(min(len(ages), common.worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            made = list(zip(ages, pool.map(_age, ages), strict=True))
    finally:
        _AGES.clear()
    return shores.Waters(water, made)


# What the workers of `waters` share.
_AGES: dict = {}


def _age(until: int) -> BaseGeometry:
    # What a year shows is the water just before it.
    at = until - 1
    fills, gone, later, islands = (_AGES[k] for k in ("fills", "gone", "later", "islands"))
    bay = shapely.union_all([s for made, s in fills if made > at])
    extra = shapely.union_all([bay, *(s for start, end, s in gone if start <= at < end)])
    undug = shapely.union_all([s for spans, s in later if not any(start <= at < end for start, end in spans)]).difference(extra if _AGES["crossing"] else bay)
    dry = shapely.union_all([undug, *(s for start, end, s in islands if start <= at < end)])
    return shores.without_specks(shapely.union_all([_AGES["water"], extra]).difference(dry))


def _drawn(entry: dict) -> BaseGeometry:
    """The area of an entry by its corners, or the shape that a city's own code made of it."""
    return entry["shape"] if "shape" in entry else place.area(entry["area"])


def won(geography: dict) -> list[tuple[int, BaseGeometry]]:
    """The land won from the bay, each piece with the year by which it was land.

    A fill marked `rest` holds whatever of its area no other fill holds: the small islands of later times that are not
    drawn one by one. The edge of a fill is the shore before it was made, so its line winds a little, as shores do that
    nobody built.
    """
    drawn = [(place.year(f["year"]), _drawn(f), f.get("rest", False)) for f in geography["fills"]]
    others = shapely.union_all([shape for _, shape, rest in drawn if not rest])
    out, earlier = [], shapely.Polygon()
    # A place is land from the first fill that holds it.
    for made, shape, rest in sorted(drawn, key=lambda d: d[0]):
        if rest:
            shape = shape.difference(others)
        shape = _winding(shape).difference(earlier)
        earlier = shapely.union_all([earlier, shape])
        out.append((made, shape))
    return out


def _winding(shape: BaseGeometry) -> BaseGeometry:
    """The same area with its edges moved by up to about 25 metres, the same way wherever two areas meet."""
    def move(c: np.ndarray) -> np.ndarray:
        x, y = c[:, 0], c[:, 1]
        dx = 14 * np.sin(x / 97 + y / 151 + 1.3) + 9 * np.sin(x / 41 - y / 63 + 0.4)
        dy = 14 * np.sin(y / 89 - x / 137 + 2.1) + 9 * np.sin(y / 37 + x / 59 + 5.0)
        return np.column_stack([x + dx, y + dy])
    return shapely.make_valid(shapely.transform(shapely.segmentize(shape, 12.0), move))


def _round(shape: BaseGeometry) -> BaseGeometry:
    return shape.buffer(4).buffer(-8).buffer(4)


def on_land(water: shores.Waters, buildings: list[Building]) -> list[Building]:
    """The buildings, each from the first year after the last age in which its middle lay in the water. Those left with
    no years are left out: a house laid out where a canal ran later, or today's on land won after it was built."""
    if not buildings:
        return buildings
    middles = shapely.get_coordinates(shapely.centroid(np.array([b.shape for b in buildings])))
    wet = _last_wet(water, middles, np.array([b.start for b in buildings]), np.array([b.end for b in buildings]))
    out = []
    for b, last in zip(buildings, wet.tolist(), strict=True):
        if last < b.start:
            out.append(b)
        elif last + 1 < b.end:
            b.start = last + 1
            out.append(b)
    return out


def trees_on_land(water: shores.Waters, trees: np.ndarray) -> np.ndarray:
    """As on_land, for the rows of city.trees.Planting: x, y, height, kind, start, end."""
    if not len(trees):
        return trees
    trees = trees.copy()
    trees[:, 4] = np.maximum(trees[:, 4], _last_wet(water, trees[:, :2], trees[:, 4], trees[:, 5]) + 1)
    return trees[trees[:, 4] < trees[:, 5]]


def _last_wet(water: shores.Waters, spots: np.ndarray, starts: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """For each place that stands from `starts` until `ends`, the last of the ages in which it lay in the water."""
    x, y = spots[:, 0], spots[:, 1]
    wet = np.full(len(spots), -99_999)
    low = -99_999
    for until, shape in water.ages:
        # The years of this age are those after the last age's until and up to its own.
        alive = np.flatnonzero((starts <= until) & (ends > low + 1))
        wet[alive[_within(shape, x[alive], y[alive])]] = until
        low = until
    return wet


def _within(shape: BaseGeometry, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    x0, y0, x1, y1 = shape.bounds
    near = np.flatnonzero((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1))
    out = np.zeros(len(x), bool)
    out[near] = shapely.contains_xy(shape, x[near], y[near])
    return out


def dry_since(water: shores.Waters, spots: np.ndarray) -> np.ndarray:
    """The last of AGES in which each place was water, or a year long ago."""
    out = np.full(len(spots), -9999)
    points = shapely.points(spots)
    for until, shape in water.ages:
        shapely.prepare(shape)
        out[shapely.contains(shape, points)] = until
    return out


def write(folder: Path, water: shores.Waters) -> Callable[[], list[dict]]:
    """As shores.write, with the files made side by side while the derivation goes on. What it returns waits for them
    and gives their entries."""
    years = water.years
    groups = [years[first:first + 3] for first in range(0, len(years), 3)]
    _WRITING["water"] = water
    gc.freeze()
    pool = ProcessPoolExecutor(len(groups), mp_context=multiprocessing.get_context("fork"))
    jobs = [pool.submit(_write, folder / f"shores-{n}.webp", group) for n, group in enumerate(groups)]

    def entries() -> list[dict]:
        try:
            for job in jobs:
                job.result()
        finally:
            pool.shutdown()
            _WRITING.clear()
        return [{"until": year, "path": f"{folder.name}/shores-{n}.webp", "channel": i} for n, group in enumerate(groups) for i, year in enumerate(group)]
    return entries


# What the workers of `write` share.
_WRITING: dict = {}


def _write(path: Path, years: list[int]) -> None:
    ground.write_shores(path, [_WRITING["water"].before(year) for year in years])
