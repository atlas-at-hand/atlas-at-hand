"""Buildings as the map stores them: outlines with heights, a roof, a kind and the years they stood.

A tile is a gzip file of 16-bit numbers, little-endian:

- header: version, buildings, trees, and how many times 32,768 buildings there are besides
- per building: kind + 256 * roof, points of its outline, number of its courts, seed, foot, ground, eaves (height over
  the ground), rise of the roof, inset of the roof, from, to; then for each court its number of points; then x and y of
  every point, the outline anticlockwise and the courts clockwise
- per tree: x, y, height, kind, from, to

A tile with stands of closed woods (trees.Woods) has version 2, a fifth number in its header with how many, and after
the trees:

- per stand: x and y of its middle, height of its tallest tree, kinds, which of its 16 trees stand (one bit each, as a
  signed number), its side, from, to. The kinds are a first kind, a second one times 8, and in eighths how many of the
  trees are of the second kind, times 64.

Lengths are tenths of a metre, places count from the tile's middle and heights from the sea, or from the city's
`datum` where it lies too high for 16 bits (place.py).
web/src/city/tiles.ts reads them.
"""

from __future__ import annotations

import gc
import gzip
import multiprocessing
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely

from atlas.derivations import common
from atlas.derivations.city.place import HALF
from atlas.derivations.city.place import here as visited

VERSION = 1
# The version of a tile that has stands.
STANDS_VERSION = 2
TILE = 1625.0
# What a building looks like. web/src/city/tiles.ts has the same numbers.
KINDS = ("hut", "house", "insula", "brick", "domus", "medieval", "tower", "palazzo", "umbertine", "flats", "villa",
         "hall", "church", "ruin", "farm", "glass", "byzantine", "wooden", "block", "mosque", "timbered", "plastered", "haussmann", "slab",
         "pavilion", "courtyard", "neoclassical", "polykatoikia", "georgian", "victorian", "semi", "council", "portland",
         "mudbrick", "bayed", "khedival", "dusty", "redbrick", "baghdadi", "siheyuan", "rammed", "palatial",
         "adobe", "tezontle", "painted",
         "log", "pastel", "stalinka", "panel",
         "gruenderzeit", "biedermeier", "gemeindebau",
         "machiya", "yashiki", "mokuzo", "jiin", "jutaku",
         "itaya", "kayabuki", "shinden",
         "inca", "canal", "falu",
         "wat",
         "stupa",
         "whitewashed",
         "venetian",
         "marrakshi",
         "harled", "ashlar",
         "swedish_log", "swedish_red", "swedish_plastered", "danish_thatched", "danish_tiled", "danish_brick",
         "tuscan",
         "flemish", "flemish_wooden",
         "nabataean", "tent",
         "harappan",
         "teotihuacano",
         "roofless",
         "quincha",
         "pagan", "pagan_white",
         "minoan",
         "senese",
         "cotto", "milanese",
         "genoese", "genoese_stone",
         "shikumen",
         "redwood",
         "ragusan",
         "rowhouse",
         "canvas",
         "cotswold")
KIND = {name: i for i, name in enumerate(KINDS)}
# Styles whose HIP roof over four corners web/src/city/tiles.ts draws as a gable instead: a ridge along the two longer
# sides, as high as the hip's rise, with the wall going up to it at both ends. `roofed` gives them that roof.
GABLED = ("swedish_log", "swedish_red", "swedish_plastered", "danish_thatched", "danish_tiled", "danish_brick", "flemish", "flemish_wooden", "shikumen", "rowhouse", "canvas", "cotswold")
# Flat; sloping up to a ridge from all sides; sloping down on both sides of a ridge between the outline and one court;
# steep along the outline and every court with a flat top, as Mansart built them.
FLAT, HIP, RING, MANSARD = 0, 1, 2, 3
# What a tree looks like: a broad-leaved tree, a stone pine, a cypress, an olive, a palm, a spruce, a Scots pine, a birch. A boulder of
# granite is stored as a tree too (vijayanagara/trees.py). It cannot be in a stand of closed woods, whose kinds have three bits each.
# TREE_KINDS in web/src/city/tiles.ts has the same names in the same order.
TREES = {"round": 0, "pine": 1, "cypress": 2, "olive": 3, "palm": 4, "spruce": 5, "scots": 6, "birch": 7, "boulder": 8}
# Coordinates at the edge of a tile may pass it by this much, as a building belongs to the tile of its middle.
LIMIT = 32_000


@dataclass
class Building:
    shape: shapely.Polygon
    kind: str
    height: float
    start: int
    end: int
    roof: int = FLAT
    rise: float = 0.0
    inset: float = 0.0
    seed: int = 0
    # Whether streets and yards lie around it, or grass.
    paved: bool = True
    # The ground it stands on, where that of its years is not today's (ground.Ground).
    ground: object | None = None


def inset(ring: np.ndarray, by: float) -> np.ndarray:
    """Every corner of an anticlockwise ring moved inwards, so that each side moves by the same distance."""
    back, ahead = ring - np.roll(ring, 1, axis=0), np.roll(ring, -1, axis=0) - ring
    back, ahead = (v / np.maximum(np.hypot(*v.T), 1e-9)[:, None] for v in (back, ahead))
    n0, n1 = np.column_stack([-back[:, 1], back[:, 0]]), np.column_stack([-ahead[:, 1], ahead[:, 0]])
    return ring + by * (n0 + n1) / np.maximum(1 + (n0 * n1).sum(axis=1), 0.2)[:, None]


def roofed(building: Building, pitch: float) -> Building:
    """The same building with a sloping roof, if its outline allows one, else with a flat one."""
    shape = building.shape
    ring = np.array(shape.exterior.coords)[:-1]
    if len(shape.interiors) == 1 and len(ring) == 4 and len(shape.interiors[0].coords) == 5:
        width = shape.exterior.distance(shape.interiors[0])
        building.roof, building.inset, building.rise = RING, width / 2, width / 2 * pitch
        return building
    if len(shape.interiors) or len(ring) > 14:
        return building
    if len(ring) == 4:
        sides = np.hypot(*(np.roll(ring, -1, axis=0) - ring).T)
        steps = [min(sides[0] + sides[2], sides[1] + sides[3]) / 4 * 0.98]
    else:
        # The middle of the roof stays flat if it must, behind the slope.
        widest = 2 * shape.area / shape.length
        steps = [widest * part for part in (0.95, 0.7, 0.45)]
    for step in steps:
        inner = shapely.Polygon(inset(ring, step))
        if inner.is_valid and inner.exterior.is_ccw and inner.area < shape.area and shape.buffer(0.05).contains(inner):
            building.roof, building.inset, building.rise = HIP, step, min(step * pitch, 5.0)
            break
    return building


def mansard(building: Building, step: float = 2.0, rise: float = 3.6) -> Building:
    """The same building with a steep roof along the street and its courts, if its outline allows one, else with a flat one."""
    shape = building.shape
    rings = [np.array(ring.coords)[:-1] for ring in (shape.exterior, *shape.interiors)]
    for part in (1.0, 0.6):
        outer, *courts = (shapely.Polygon(inset(ring, step * part)) for ring in rings)
        if not all(p.is_valid for p in (outer, *courts)) or not outer.exterior.is_ccw or any(p.exterior.is_ccw for p in courts):
            continue
        top = shapely.Polygon(outer.exterior, [p.exterior for p in courts])
        if top.is_valid and shape.buffer(0.05).contains(top):
            building.roof, building.inset, building.rise = MANSARD, step * part, rise * (0.5 + part / 2)
            break
    return building


def clean(shape: shapely.Polygon, tolerance: float) -> shapely.Polygon | None:
    """An outline without corners that do not show, anticlockwise with its courts clockwise."""
    shape = shape.simplify(tolerance)
    if shape.geom_type != "Polygon" or shape.is_empty or not shape.is_valid:
        return None
    courts = [ring for ring in shape.interiors if shapely.Polygon(ring).area > 20]
    return shapely.geometry.polygon.orient(shapely.Polygon(shape.exterior, courts))


def tile_of(x: float, y: float) -> tuple[int, int]:
    return int((x + HALF) // TILE), int((y + HALF) // TILE)


def middle(tile: tuple[int, int]) -> tuple[float, float]:
    return (tile[0] + 0.5) * TILE - HALF, (tile[1] + 0.5) * TILE - HALF


def write(folder: Path, buildings: list[Building], trees: np.ndarray, ground, stands: np.ndarray | None = None, earlier: tuple | None = None) -> list[dict]:
    """The tiles, and their entries for the index. `trees` has rows of x, y, height, kind, from, to, and `stands` rows of
    x, y, height, kinds, which trees stand, side, from, to (trees.Woods). `earlier` is a year and the ground until then,
    on which the buildings stood that were gone by that year."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.bin"):
        old.unlink()
    grouped: dict[tuple[int, int], list[Building]] = defaultdict(list)
    for building in buildings:
        at = building.shape.centroid
        if abs(at.x) < HALF and abs(at.y) < HALF:
            grouped[tile_of(at.x, at.y)].append(building)
    planted: dict[tuple[int, int], np.ndarray] = {}
    if len(trees):
        cells = np.floor((trees[:, :2] + HALF) / TILE).astype(int)
        for cell in np.unique(cells, axis=0):
            planted[tuple(int(c) for c in cell)] = trees[(cells == cell).all(axis=1)]
    stood: dict[tuple[int, int], np.ndarray] = {}
    if stands is not None and len(stands):
        cells = np.floor((stands[:, :2] + HALF) / TILE).astype(int)
        for cell in np.unique(cells, axis=0):
            stood[tuple(int(c) for c in cell)] = stands[(cells == cell).all(axis=1)]
    tiles = sorted(grouped.keys() | planted.keys() | stood.keys())
    _WRITING.update(folder=folder, grouped=grouped, planted=planted, stood=stood, ground=ground, earlier=earlier, datum=visited().datum)
    try:
        # Large cities write their tiles side by side, in workers that share the buildings without copying them.
        if sum(map(len, grouped.values())) < 200_000:
            return [_write_tile(tile) for tile in tiles]
        # Without the freeze, the collector in each worker would copy the memory of all the buildings.
        gc.freeze()
        with ProcessPoolExecutor(common.worker_count(), mp_context=multiprocessing.get_context("fork")) as pool:
            return list(pool.map(_write_tile, tiles, chunksize=1))
    finally:
        gc.unfreeze()
        _WRITING.clear()


# What the workers of `write` share.
_WRITING: dict = {}


def _write_tile(tile: tuple[int, int]) -> dict:
    folder, ground, datum, earlier = _WRITING["folder"], _WRITING["ground"], _WRITING["datum"], _WRITING["earlier"]
    x0, y0 = middle(tile)
    group = sorted(_WRITING["grouped"].get(tile, []), key=lambda b: b.start)
    numbers: list[int] = [VERSION, len(group) % 32_768, 0, len(group) // 32_768]
    low, high = np.inf, -np.inf
    for b in group:
        rings = [np.array(b.shape.exterior.coords)[:-1], *(np.array(r.coords)[:-1] for r in b.shape.interiors)]
        under = b.ground or (earlier[1] if earlier and b.end <= earlier[0] else ground)
        heights = under.at(rings[0][:, 0], rings[0][:, 1])
        foot, floor = float(heights.min()) - 1.5, float(np.median(heights))
        numbers += [KIND[b.kind] + 256 * b.roof, len(rings[0]), len(rings) - 1, b.seed % 32768, _tenths(foot - datum), _tenths(floor - datum),
                    _tenths(b.height), _tenths(b.rise), _tenths(b.inset), b.start, b.end]
        numbers += [len(r) for r in rings[1:]]
        for ring in rings:
            numbers += np.clip(np.rint((ring - (x0, y0)) * 10), -LIMIT, LIMIT).astype(int).ravel().tolist()
        low, high = min(low, foot), max(high, floor + b.height + b.rise)
    here = _WRITING["planted"].get(tile, np.empty((0, 6)))
    numbers[2] = len(here)
    rows = np.column_stack([np.rint((here[:, :2] - (x0, y0)) * 10), np.rint(here[:, 2] * 10), here[:, 3:]]).astype(int)
    if len(here):
        base = ground.at(here[:, 0], here[:, 1])
        low, high = min(low, float(base.min())), max(high, float(base.max()) + 25)
    if len(here) > 32_767:
        raise ValueError(f"tile {tile} has {len(here)} trees, and a tile holds at most 32,767")
    numbers += rows.ravel().tolist()
    if len(stands := _WRITING["stood"].get(tile, np.empty((0, 8)))):
        if len(stands) > 32_767:
            raise ValueError(f"tile {tile} has {len(stands)} stands, and a tile holds at most 32,767")
        numbers[0] = STANDS_VERSION
        numbers.insert(4, len(stands))
        mask = stands[:, 4].astype(int)
        numbers += np.column_stack([np.rint((stands[:, :2] - (x0, y0)) * 10), np.rint(stands[:, 2] * 10), stands[:, 3], np.where(mask >= 32_768, mask - 65_536, mask),
                                    np.rint(stands[:, 5] * 10), stands[:, 6:]]).astype(int).ravel().tolist()
        base = ground.at(stands[:, 0], stands[:, 1])
        low, high = min(low, float(base.min())), max(high, float(base.max()) + 25)
    data = np.array(numbers, dtype="<i2").tobytes()
    name = f"{tile[0]}-{tile[1]}.bin"
    (folder / name).write_bytes(gzip.compress(data, 9, mtime=0))
    years = [(b.start, b.end) for b in group]
    return {"path": name, "x": x0, "y": y0, "buildings": len(group),
            "from": min((a for a, _ in years), default=0), "to": max((b for _, b in years), default=0),
            "low": round(low, 1), "high": round(high, 1)}


def read(folder: Path, tiles: list[dict]) -> tuple[list[Building], np.ndarray]:
    """The buildings and the trees of a city from its tiles, for changes to a city whose sources are away. `tiles` are their
    entries in the index, with paths from `folder`. The tiles do not say which buildings stand in grass, so all count as
    paved, and stands of woods are not read."""
    out, trees = [], []
    for tile in tiles:
        numbers = np.frombuffer(gzip.decompress((folder / tile["path"]).read_bytes()), "<i2").astype(int)
        if numbers[0] != VERSION:
            raise ValueError(f"{tile['path']} has stands of woods, which cannot be read back")
        at, middle_ = 4, (tile["x"], tile["y"])
        for _ in range(numbers[1] + 32_768 * numbers[3]):
            look, corners, courts, seed, _, _, height, rise, step, start, end = numbers[at:at + 11].tolist()
            sizes = [corners, *numbers[at + 11:at + 11 + courts].tolist()]
            at += 11 + courts
            rings = []
            for size in sizes:
                rings.append(numbers[at:at + 2 * size].reshape(-1, 2) / 10 + middle_)
                at += 2 * size
            out.append(Building(shapely.Polygon(rings[0], rings[1:]), KINDS[look % 256], height / 10, start, end, look // 256, rise / 10, step / 10, seed))
        rows = numbers[at:at + 6 * numbers[2]].reshape(-1, 6)
        trees.append(np.column_stack([rows[:, :2] / 10 + middle_, rows[:, 2] / 10, rows[:, 3:]]))
    return out, np.vstack(trees) if trees else np.empty((0, 6))


def _tenths(metres: float) -> int:
    return int(np.clip(round(metres * 10), -LIMIT, LIMIT))
