"""Likely ways over land, along rivers and over sea between two places, on the terrain of today.

The least costly way over a grid: on land around steep and high ground and water, at sea around the coast. Ground of the
wrong kind costs much but is not closed, since the grid is too coarse for the narrowest straits and fords.
"""

from __future__ import annotations

from functools import cache
from typing import Literal

import numpy as np
import rasterio
import shapely
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra

from atlas.paths import data_dir

Kind = Literal["land", "river", "sea"]
Line = list[tuple[float, float]]

# Cells to a degree in the grid of terrain, and the most cells a search takes.
PARTS = 30
MOST = 900_000
KM = 111.19
# How much more a kilometre costs over the wrong kind of ground, close to a coast at sea, and beside a river.
WRONG, COAST, ASHORE = 60.0, 1.6, 5.0
# Kilometres on the wrong ground that call for a search with more room, and the most room it gets, in degrees.
ASTRAY, WIDEST = 60.0, 60.0
# The steps to the cells around one: to its neighbours, and as a knight moves.
STEPS = [(0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (1, -2), (2, -1)]


@cache
def heights() -> np.ndarray:
    """Metres above the sea of today, north at the top, in whole metres."""
    with rasterio.open(data_dir() / "derived" / "gebco-2026" / "surface.2arcmin.tif") as raster:
        return np.nan_to_num(raster.read(1)).round().astype("int16")


# A place in each sea that the grid does not join to the ocean, or may not: Marmara, the Black Sea, Azov and the Baltic.
SEAS = ((-30.0, 30.0), (28.0, 40.7), (34.0, 43.0), (36.5, 46.0), (19.5, 57.0))
# The Caspian lies this many metres below the ocean, and the dry land around it below 0 too.
CASPIAN, CASPIAN_SHORE = (50.5, 41.0), -27


@cache
def water() -> np.ndarray:
    """The sea and the Caspian in the same grid. Land below the sea, as at Astrakhan, Jericho and Turpan, is land."""
    grid = heights()

    def joined(low: np.ndarray, places: tuple[tuple[float, float], ...]) -> np.ndarray:
        parts, _ = ndimage.label(low, structure=np.ones((3, 3)))
        found = {int(parts[int((90 - lat) * PARTS), int((lon + 180) * PARTS)]) for lon, lat in places} - {0}
        # The grid ends at 180 degrees, but the sea does not.
        ends = parts[:, [0, -1]]
        ends = ends[(ends > 0).all(axis=1) & np.isin(ends, list(found)).any(axis=1)]
        return np.isin(parts, list(found | set(ends.ravel().tolist())))

    return joined(grid < 0, SEAS) | joined(grid < CASPIAN_SHORE, (CASPIAN,))


def between(a: tuple[float, float], b: tuple[float, float], kind: Kind, rivers: shapely.STRtree | None = None) -> Line:
    """The way from `a` to `b`, both ends included. Longitudes run on past 180 degrees."""
    bx = a[0] + (b[0] - a[0] + 540) % 360 - 180
    span = max(abs(bx - a[0]), abs(b[1] - a[1]))
    if span < 0.12:
        return [a, (bx, b[1])]
    margin = min(25.0, max(1.5, span * (0.5 if kind == "sea" else 0.3)))
    line, wrong = _within(a, (bx, b[1]), margin, kind, rivers)
    # A way straight through what it should go around may only have had too little room.
    while wrong > ASTRAY and margin < WIDEST:
        margin = min(WIDEST, 2 * margin)
        wider, less = _within(a, (bx, b[1]), margin, kind, rivers)
        if less < wrong:
            line, wrong = wider, less
    return line


def _within(a: tuple[float, float], b: tuple[float, float], margin: float, kind: Kind, rivers: shapely.STRtree | None) -> tuple[Line, float]:
    """The way that stays within some degrees of both ends, and its kilometres on the wrong ground."""
    west, east = min(a[0], b[0]) - margin, max(a[0], b[0]) + margin
    south, north = max(-78.0, min(a[1], b[1]) - margin), min(84.0, max(a[1], b[1]) + margin)
    step = max(1, int(np.ceil(np.sqrt((east - west) * (north - south) * PARTS**2 / MOST))))
    ground, cost, lon, lat = _window(west, east, south, north, step, kind, rivers)

    def cell(x: float, y: float) -> tuple[int, int]:
        return int(np.abs(lat - y).argmin()), int(np.abs(lon - x).argmin())

    start, end = _snapped(cell(*a), ground), _snapped(cell(*b), ground)
    cells = _cheapest(cost, lat, step, start, end)
    points = [(float(lon[c]), float(lat[r])) for r, c in cells]
    wrong = sum(not ground[c] for c in cells) * step / PARTS * KM
    points = _pulled(cells, points, ground) if kind == "sea" else smooth(points, step / PARTS)
    return [a, *points[1:-1], b], wrong


def _window(west: float, east: float, south: float, north: float, step: int, kind: Kind, rivers: shapely.STRtree | None):
    grid = heights()
    rows = np.arange(int((90 - north) * PARTS), int((90 - south) * PARTS) // step * step or step)
    rows = rows[: len(rows) // step * step]
    columns = np.arange(int(np.floor((west + 180) * PARTS)), int(np.ceil((east + 180) * PARTS)))
    columns = columns[: len(columns) // step * step]
    cells = np.ix_(rows, columns % grid.shape[1])
    blocks = (len(rows) // step, step, len(columns) // step, step)
    height = grid[cells].astype("float32").reshape(blocks).mean(axis=(1, 3))
    sea = water()[cells].reshape(blocks).mean(axis=(1, 3))
    lat = 90 - (rows.reshape(-1, step).mean(axis=1) + 0.5) / PARTS
    lon = (columns.reshape(-1, step).mean(axis=1) + 0.5) / PARTS - 180
    if kind == "sea":
        good = sea >= 0.5
        cost = np.where(good, 1.0, WRONG)
        cost[good & ndimage.binary_dilation(~good, iterations=max(1, 3 // step))] = COAST
    else:
        good = sea < 0.5
        size = step / PARTS * KM * 1000
        down, across = np.gradient(height)
        slope = np.hypot(down / size, across / (size * np.cos(np.radians(lat))[:, None]))
        cost = 1 + np.minimum(12, (slope / 0.02) ** 2) + np.clip((height - 2500) / 800, 0, 6)
        cost = np.where(good, cost, WRONG)
        if kind == "river":
            beside = _beside(rivers, lon, lat, step) if rivers is not None else np.zeros(good.shape, bool)
            cost, good = np.where(beside, 1.0, ASHORE), beside if beside.any() else good
    return good, cost, lon, lat


def _beside(rivers: shapely.STRtree, lon: np.ndarray, lat: np.ndarray, step: int) -> np.ndarray:
    """The cells that a river runs through."""
    out = np.zeros((len(lat), len(lon)), bool)
    box = shapely.box(lon[0], lat[-1], lon[-1], lat[0])
    size = step / PARTS
    for line in rivers.geometries[rivers.query(box)]:
        points = shapely.get_coordinates(shapely.segmentize(line, size / 3))
        r, c = np.round((lat[0] - points[:, 1]) / size).astype(int), np.round((points[:, 0] - lon[0]) / size).astype(int)
        inside = (r >= 0) & (r < len(lat)) & (c >= 0) & (c < len(lon))
        out[r[inside], c[inside]] = True
    return ndimage.binary_dilation(out, structure=np.ones((3, 3)))


def _snapped(at: tuple[int, int], good: np.ndarray, reach: int = 12) -> tuple[int, int]:
    """The nearest cell of the right ground: a port lies on land, and its ships beside it."""
    r, c = at
    top, left = max(0, r - reach), max(0, c - reach)
    near = np.argwhere(good[top:r + reach + 1, left:c + reach + 1])
    if good[r, c] or not len(near):
        return at
    away = np.hypot(near[:, 0] + top - r, near[:, 1] + left - c)
    found = near[away.argmin()]
    return int(found[0]) + top, int(found[1]) + left


def _cheapest(cost: np.ndarray, lat: np.ndarray, step: int, start: tuple[int, int], end: tuple[int, int]) -> list[tuple[int, int]]:
    height, width = cost.shape
    number = np.arange(height * width).reshape(height, width)
    size = step / PARTS * KM
    across = np.cos(np.radians(lat)) * size
    rows, columns, prices = [], [], []
    for dr, dc in STEPS:
        one = (slice(0, height - dr), slice(max(0, -dc), width - max(0, dc)))
        two = (slice(dr, height), slice(max(0, dc), width - max(0, -dc)))
        length = np.hypot(dr * size, dc * across[: height - dr])[:, None]
        price = (cost[one] + cost[two]) / 2
        if abs(dr) + abs(dc) == 3:
            # A knight's move passes between two cells, so it may not leap over dear ones.
            for r, c in ((dr // 2, dc // 2 if abs(dc) == 2 else 0), (dr - dr // 2, dc - (dc // 2 if abs(dc) == 2 else 0))):
                between_ = cost[one[0].start + r: one[0].stop + r, max(0, -dc) + c: width - max(0, dc) + c]
                price = np.maximum(price, between_)
        rows.append(number[one].ravel())
        columns.append(number[two].ravel())
        prices.append((price * length).ravel())
    graph = sparse.csr_array((np.concatenate(prices), (np.concatenate(rows), np.concatenate(columns))), shape=(number.size, number.size))
    first, last = number[start], number[end]
    _, before = dijkstra(graph, directed=False, indices=first, return_predecessors=True)
    way = [int(last)]
    while way[-1] != first:
        way.append(int(before[way[-1]]))
        if way[-1] < 0:
            raise ValueError("no way was found")
    return [divmod(cell, width) for cell in reversed(way)]


def _pulled(cells: list[tuple[int, int]], points: Line, good: np.ndarray) -> Line:
    """The way pulled straight wherever nothing lies between, since a grid only knows a few directions."""
    out, at = [points[0]], 0
    while at < len(cells) - 1:
        reach = len(cells) - 1
        while reach > at + 1 and not _clear(cells[at], cells[reach], good):
            reach = at + max(1, int((reach - at) * 0.8))
        out.append(points[reach])
        at = reach
    return out


def _clear(a: tuple[int, int], b: tuple[int, int], good: np.ndarray) -> bool:
    count = 2 * max(abs(a[0] - b[0]), abs(a[1] - b[1])) + 1
    return bool(good[np.linspace(a[0], b[0], count).round().astype(int), np.linspace(a[1], b[1], count).round().astype(int)].all())


def smooth(points: Line, size: float) -> Line:
    """Without the corners of the grid."""
    if len(points) < 3:
        return points
    line = shapely.get_coordinates(shapely.simplify(shapely.linestrings(points), size * 0.8))
    for _ in range(2):
        if len(line) < 3:
            break
        a, b = line[:-1], line[1:]
        cut = np.stack([a * 0.75 + b * 0.25, a * 0.25 + b * 0.75], axis=1).reshape(-1, 2)
        line = np.vstack([line[:1], cut[1:-1], line[-1:]])
    return [(float(x), float(y)) for x, y in line]


def rounded(points: Line, ports: list[tuple[float, float]]) -> Line:
    """A way at sea without sharp corners on the open water. It still touches its ports, and rounds no cape over land."""
    wet = water()

    def open_water(a: np.ndarray, b: np.ndarray) -> bool:
        line = np.linspace(a, b, 2 + int(np.abs(b - a).max() * PARTS))
        rows = np.clip(((90 - line[:, 1]) * PARTS).astype(int), 0, wet.shape[0] - 1)
        return bool(wet[rows, ((line[:, 0] + 180) * PARTS).astype(int) % wet.shape[1]].all())

    def port(at: np.ndarray) -> bool:
        return any(np.hypot((at[0] - x + 180) % 360 - 180, at[1] - y) < 0.5 for x, y in ports)

    line = [np.array(point, float) for point in points]
    for turn in range(3):
        out = line[:1]
        for before, at, after in zip(line, line[1:], line[2:]):
            # At most this many degrees from the corner, so that a lane across an ocean keeps its course.
            most = 6 / 2**turn
            ends = [at + (other - at) * min(0.3, most / max(np.hypot(*(other - at)), 1e-9)) for other in (before, after)]
            out += ends if not port(at) and open_water(*ends) else [at]
        line = [*out, line[-1]]
    return [(float(x), float(y)) for x, y in line]
