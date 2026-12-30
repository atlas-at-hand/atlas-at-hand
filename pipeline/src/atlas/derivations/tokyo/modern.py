"""Today's buildings of Tokyo, with the years they were built.

Inside the 23 wards the outlines and heights are PLATEAU's, whose heights were measured from the air. Beyond them they
come from OpenStreetMap, with the mean height of their hectare from satellites. No building in either carries a year,
so each takes one by rule from its kind and height, never before its ground was land or built up, and never before 1946
where the fires of 1945 burned.

There are over a million and a half of them, too many for the map. Within MIDDLE of the city's middle each stands on
its own. Farther out, low houses close together are joined into one block per group (`blocks`), which is what one sees
of them from the height at which the map shows those parts.
"""

from __future__ import annotations

import gc
import multiprocessing
import os
import zlib
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations import city, common
from atlas.derivations.city import built, landmarks, place, today
from atlas.derivations.city.buildings import Building, clean, roofed, tile_of
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import dice, started
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, plateau
from atlas.importers.osm import Feature

# Metres from the middle within which every building stands on its own.
MIDDLE = 3800.0
# Smaller outlines are sheds and scraps.
SMALLEST = 20.0
# Outside the middle, buildings this high, or this large, stand on their own. Lower ones close together become blocks.
HIGH, LARGE = 18.0, 450.0
# Houses closer than twice this many metres join into one block, whose outline loses corners smaller than SMOOTH.
# Beyond FAR, which the map shows only from high up, blocks take in the narrow lanes between them too.
JOIN, SMOOTH = 2.0, 2.5
FAR, FAR_JOIN, FAR_SMOOTH = 8000.0, 4.0, 8.0
# Each tile of the map is one job, and there are a few hundred of them.
WORKERS = int(os.environ.get("ATLAS_WORKERS") or min(os.cpu_count() or 1, 64))
# Japan's height limit of 31 metres held until 1963. Higher than this only came after it.
LIMIT = 31.0

WOODEN = "普通建物"
SHEDS = ("普通無壁舎", "堅ろう無壁舎")
HOMES = {"住宅"}
FLATS = {"共同住宅", "店舗等併用住宅", "作業所併用住宅"}
OFFICES = {"業務施設", "商業施設", "宿泊施設", "官公庁施設"}
WORKS = {"運輸倉庫施設", "工場", "供給処理施設", "農林漁業用施設"}


@dataclass
class Row:
    """A building of today before it gets its years and looks."""

    name: str
    shape: shapely.Polygon
    usage: str | None
    wooden: bool
    height: float | None
    floors: int | None
    tags: dict


def rows(data_dir: Path, features: list[Feature], source: str = plateau.SOURCE_ID) -> list[Row]:
    """PLATEAU's buildings, and OpenStreetMap's where PLATEAU has none."""
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    paths = [raw_path(data_dir, f.sha256) for f in city.lock(source).files]
    houses = [h for h in plateau.read(paths, (lon[0], lat[0], lon[1], lat[1])) if h.kind not in SHEDS]
    shapes = shapely.make_valid(place.plane(np.array([h.shape for h in houses])))
    # Every polygon of each outline, which make_valid can nest one level deep.
    first, which = shapely.get_parts(shapes, return_index=True)
    pieces, inner = shapely.get_parts(first, return_index=True)
    which = which[inner]
    keep = (shapely.get_type_id(pieces) == 3) & (shapely.area(pieces) >= SMALLEST)
    pieces, which = pieces[keep], which[keep]
    part = np.arange(len(which)) - np.searchsorted(which, which)
    out = []
    for piece, i, k in zip(pieces.tolist(), which.tolist(), part.tolist(), strict=True):
        house = houses[i]
        out.append(Row(f"{house.id}.{k}", piece, house.usage, house.kind == WOODEN, house.height, house.floors, {}))
    # Where PLATEAU has no building within a few hundred metres, the city lies beyond the wards.
    covered = cKDTree(shapely.get_coordinates(shapely.centroid(pieces)))
    # Only buildings far from PLATEAU's go through the slower checks of today.outlines.
    candidates = [f for f in features if "building" in f.tags and f.shape.geom_type.endswith("Polygon")]
    bounds = shapely.bounds(np.array([f.shape for f in candidates]))
    x, y = place.to_plane((bounds[:, 0] + bounds[:, 2]) / 2, (bounds[:, 1] + bounds[:, 3]) / 2)
    far, _ = covered.query(np.column_stack([x, y]), distance_upper_bound=120)
    outlines = today.outlines([f for f, d in zip(candidates, far, strict=True) if d == np.inf], set())
    near, _ = covered.query(np.array([o.middle.coords[0] for o in outlines]), distance_upper_bound=150)
    for outline, distance in zip(outlines, near, strict=True):
        if distance < np.inf:
            continue
        tags = outline.tags
        out.append(Row(outline.name, outline.shape, None, tags.get("building") in today.HOUSES, today.number(tags.get("height")),
                       int(n) if (n := today.number(tags.get("building:levels"))) else None, tags))
    return out


def worship(features: list[Feature]) -> shapely.Geometry:
    """Today's temples and shrines, whose halls are drawn as such."""
    shapes = [place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon")
              and (f.tags.get("amenity") == "place_of_worship" and f.tags.get("religion") in ("buddhist", "shinto") or f.tags.get("building") in ("temple", "shrine"))]
    return shapely.union_all([s for s in shapes if s.area < 60_000])


def year_of(row: Row, height: float, rng: np.random.Generator) -> int:
    """A year by rule: most of Tokyo's buildings are young, the high ones younger still."""
    if height > 150:
        return int(rng.integers(1978, 2025))
    if height > 100:
        return int(rng.triangular(1971, 2006, 2025))
    if height > LIMIT:
        return int(rng.triangular(1965, 2000, 2025))
    if row.wooden:
        return int(rng.triangular(1955, 1992, 2025))
    return int(rng.triangular(1960, 1990, 2025))


def looks(row: Row, year: int, height: float, holy: bool, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, the height of the walls and the pitch of a roof, or 0 for a flat one."""
    use, area = row.usage, row.shape.area
    if holy and row.wooden or holy and height < 16:
        return "jiin", max(4.0, height * 0.55), 0.9
    if use in WORKS or (area > 2500 and height < 16):
        return "hall", height, 0.0
    if row.wooden and height < 13:
        kind = "mokuzo" if year < 1980 or (use in FLATS and rng.random() < 0.5) else "jutaku"
        return kind, max(3.2, height * 0.72), 0.55 if area < 260 else 0.0
    if use in OFFICES or height > 45:
        return ("glass" if height > 60 and rng.random() < 0.55 else "slab"), height, 0.0
    if height < 8 and use in HOMES:
        return "jutaku", max(3.2, height * 0.8), 0.0
    return "flats", height, 0.0


@dataclass
class Context:
    """What decides the year of a building besides its kind."""

    growth: Growth
    # The year by which each fill was land.
    fills: list[tuple[int, shapely.Geometry]]
    burned: shapely.Geometry


def buildings(found: list[Row], data_dir: Path, context: Context, holy: shapely.Geometry, taken: list, middle: tuple[float, float] = (0.0, 0.0)) -> list[Building]:
    """Every building of today with its years, kind and height, without those whose ground a landmark takes, the low
    ones outside the middle joined into blocks. A tile of the map at a time, in parallel. `middle` is where the dense
    town lies, if that is not the ground's own middle."""
    middles = shapely.get_coordinates(shapely.centroid(np.array([r.shape for r in found])))
    x, y = middles[:, 0], middles[:, 1]
    throws = np.array([zlib.crc32(r.name.encode()) for r in found]) / 2**32
    seen = _seen(built.shares(data_dir, x, y), throws)
    mean = built.heights(data_dir, x, y)
    sacred = shapely.contains_xy(holy, x, y)
    fired = shapely.contains_xy(context.burned, x, y)
    land = np.full(len(found), -9999)
    for made, shape in context.fills:
        inside = _within(shape, x, y)
        land[inside] = np.maximum(land[inside], made)
    # When the town reached each place: between the last outline of the growth that leaves it out and the first that holds it.
    reached = np.full(len(found), 1960)
    open_ = np.ones(len(found), bool)
    last = context.growth.steps[0][0] - context.growth.before
    for year, shape in context.growth.steps:
        inside = open_ & _within(shape.context, x, y)
        reached[inside] = (last + throws[inside] * (year - last)).astype(int)
        open_ &= ~inside
        last = year
    tiles: dict[tuple[int, int], list[int]] = {}
    for i, (px, py) in enumerate(middles.tolist()):
        tiles.setdefault(tile_of(px, py), []).append(i)
    common.SHARED.clear()
    common.SHARED.update(found=found, seen=seen, mean=mean, sacred=sacred, fired=fired, land=land, reached=reached, taken=taken, middle=middle)
    try:
        gc.freeze()
        with ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("fork")) as pool:
            return [b for group in pool.map(_tile, tiles.values(), chunksize=1) for b in group]
    finally:
        common.SHARED.clear()


def _within(shape: shapely.Geometry, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Which places lie inside a shape, looking closely only at those inside its bounds."""
    x0, y0, x1, y1 = shape.bounds
    near = np.flatnonzero((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1))
    out = np.zeros(len(x), bool)
    out[near] = shapely.contains_xy(shape, x[near], y[near])
    return out


def _seen(shares: np.ndarray, throws: np.ndarray) -> np.ndarray:
    """As built.years for a million buildings at once, after 1975 only: a year from when each one's hectare was built up."""
    epochs = np.array(ghsl_built.EPOCHS, float)
    at = throws * shares[:, -1]
    j = np.clip((shares < at[:, None]).sum(axis=1), 1, len(epochs) - 1)
    rows = np.arange(len(at))
    low, high = shares[rows, j - 1], shares[rows, j]
    share = np.where(high > low, (at - low) / np.where(high > low, high - low, 1), 1)
    out = (epochs[j - 1] + np.clip(share, 0, 1) * (epochs[j] - epochs[j - 1])).astype(int)
    out[at <= shares[:, 0]] = 0
    return np.where(shares[:, -1] <= 0, 1990 + (throws * 25).astype(int), out)


def _tile(indices: list[int]) -> list[Building]:
    shared = common.SHARED
    out = [b for i in indices if (b := _building(i, shared)) is not None]
    out = landmarks.cleared(out, shared["taken"]) if shared["taken"] else out
    middle = shared["middle"]
    far = bool(len(out)) and _away(out[0], middle) > FAR
    alone = [b for b in out if single(b, middle)]
    if far:
        for b in alone:
            if not b.rise:
                b.shape = clean(b.shape, 1.2) or b.shape
    return alone + _join([b for b in out if not single(b, middle)], *((FAR_JOIN, FAR_SMOOTH) if far else (JOIN, SMOOTH)))


def _building(i: int, shared: dict) -> Building | None:
    row = shared["found"][i]
    rng = dice(row.name)
    rng.random()
    mean, fired = shared["mean"][i], shared["fired"][i]
    height = row.height if row.height and 2 < row.height < 400 else (row.floors * 3.1 + 0.8 if row.floors else max(3.5, (mean or 7) * rng.uniform(0.7, 1.3)))
    year = started(row.tags, rng) or year_of(row, height, rng)
    reached = int(shared["reached"][i])
    # Few houses in the burned areas are older than the fires, and in others a few old ones are left.
    if not fired and row.wooden and height < 10 and reached < 1950 and rng.random() < 0.04:
        year = int(rng.integers(max(reached, 1912), 1956))
    seen = shared["seen"][i]
    year = max(year, reached + 3, shared["land"][i] + int(rng.integers(3, 15)), seen if seen > 1980 else 0)
    if fired:
        year = max(year, 1946 + int(rng.integers(0, 6)))
    kind, walls, pitch = looks(row, year, height, bool(shared["sacred"][i]), rng)
    shape = clean(row.shape, 0.4)
    if shape is None:
        return None
    b = Building(shape, kind, walls, int(min(year, 2025)), place.NOW, seed=int(rng.integers(1, 32000)))
    return roofed(b, pitch) if pitch else b


def _away(b: Building, middle: tuple[float, float]) -> float:
    x, y = b.shape.centroid.coords[0]
    return float(np.hypot(x - middle[0], y - middle[1]))


def single(b: Building, middle: tuple[float, float] = (0.0, 0.0)) -> bool:
    """Whether a building stands on its own on the map, or joins its neighbours in a block. Beyond FAR all but the high
    ones and the very large ones join."""
    away = _away(b, middle)
    if away < MIDDLE or b.kind == "jiin":
        return True
    if away > FAR:
        return b.height + b.rise > LIMIT or b.shape.area > 3000
    return b.height + b.rise > HIGH or b.shape.area > LARGE or b.kind == "hall"


def _join(group: list[Building], join: float = JOIN, smooth: float = SMOOTH) -> list[Building]:
    """One block per group of houses whose walls are within twice `join` metres. Its height is their mean, its year their median."""
    if not group:
        return []
    shapes = np.array([b.shape for b in group])
    whole = shapely.union_all([s.buffer(join, quad_segs=1, join_style="mitre") for s in shapes]).buffer(-join, join_style="mitre")
    parts = [p for p in place.polygons(whole) if p.area > SMALLEST]
    tree = shapely.STRtree(shapely.centroid(shapes))
    out = []
    for part in parts:
        inside = tree.query(part, predicate="contains")
        if not len(inside):
            continue
        members = [group[i] for i in inside]
        areas = np.array([m.shape.area for m in members])
        height = float(np.average([m.height + m.rise * 0.5 for m in members], weights=areas))
        start = int(np.median([m.start for m in members]))
        kinds = [m.kind for m in members]
        kind = max(set(kinds), key=lambda k: areas[[i for i, x in enumerate(kinds) if x == k]].sum())
        shape = clean(part.simplify(smooth), 0.8)
        if shape is None:
            continue
        out.append(Building(shape, kind, height, start, place.NOW, seed=members[0].seed))
    return out
