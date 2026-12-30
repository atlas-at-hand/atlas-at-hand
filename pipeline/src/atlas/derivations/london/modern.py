"""Today's buildings of London: outlines from OpenStreetMap, with years and heights from Colouring London.

Most of those years are round ones, from the first old map that shows a building, so they are spread out over the time
before it. Houses without a year share out the ages that the Council Tax lists give for the homes of their small area,
terrace by terrace. Outside the middle, houses of one age that touch are drawn as one.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage

from atlas.derivations import city
from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, clean, mansard, roofed
from atlas.derivations.city.lots import Growth, box_around
from atlas.fetch import raw_path
from atlas.importers import colouring_london, voa_build_period
from atlas.importers.osm import Feature

# Sheds and garages are left out: square metres in the middle and beyond it, and where the middle ends in metres.
SMALLEST, MIDDLE = (28, 48), 3000
# Years from old maps came with these ranges, and stand for the first map that shows a house.
FROM_MAPS = {(1880, 1899), (1900, 1919), (1920, 1939)}
# Until these years hardly any house was taller than this many metres. The taller ones took the place of others in the years after.
TALL, REBUILT = ((1890, 27), (1950, 40)), (1955, 2005)
# Streets and whole estates were built in one go, over about this many metres.
TERRACE = 130
TOWER = 46
NAVE = 14.0
# A house that touches another one of its age joins it up to this many square metres.
JOINED = 1300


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
    listed: bool


class Terraces:
    """A number from 0 to 1 for each place, nearly the same for neighbours, and as often high as low."""

    def __init__(self, seed: int):
        cells = int(2 * place.HALF / TERRACE) + 2
        self.grid = np.random.default_rng(seed).random((cells, cells))

    def at(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        column, row = (np.asarray(x) + place.HALF) / TERRACE, (np.asarray(y) + place.HALF) / TERRACE
        value = ndimage.map_coordinates(self.grid, [row, column], order=0, mode="nearest") * 0.7 + ndimage.map_coordinates(self.grid, [row, column], order=1, mode="nearest") * 0.3
        return np.argsort(np.argsort(value)) / max(len(value) - 1, 1)


def _rows(data_dir: Path) -> dict[str, np.ndarray]:
    """What Colouring London knows of the buildings on the city's plane. Reading its table takes a minute, so they are kept in data/derived."""
    file = city.lock(colouring_london.SOURCE_ID).get(colouring_london.FILE)
    kept = data_dir / "derived" / f"london-colouring-{file.sha256[:12]}.npz"
    if not kept.exists():
        (west, east), (south, north) = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
        found = list(colouring_london.read(raw_path(data_dir, file.sha256), (west, south, east, north)))
        x, y = place.to_plane([r.lon for r in found], [r.lat for r in found])
        kept.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(kept, x=x, y=y, **{name: np.array([getattr(r, name) or 0 for r in found], float) for name in ("year", "low", "high", "height", "storeys")},
                            listed=np.array([bool(r.grade) for r in found]))
    with np.load(kept) as data:
        return dict(data)


def _of_a_castle(tags: dict[str, str]) -> bool:
    """The walls and towers of the Tower of London, which its landmark draws."""
    return tags["building"] == "ruins" or (tags["building"] == "castle" and tags.get("name", "Tower").endswith("Tower"))


def houses(features: list[Feature], taken: set[str], growth: Growth, data_dir: Path, years: dict[str, int], seed: int = 1890) -> list[House]:
    """Today's houses. `years` are those of buildings that the sources give wrongly."""
    found = [o for o in today.outlines(features, taken) if o.tags["building"] not in today.SMALL and not _of_a_castle(o.tags) and o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > MIDDLE)]]
    shapes = np.array([o.shape for o in found], dtype=object)
    spots = shapely.get_coordinates(shapely.centroid(shapes))
    rows = _rows(data_dir)
    known = shapely.points(rows["x"], rows["y"])
    house, row = shapely.STRtree(known).query(shapes, predicate="contains")
    # Of several entries inside one outline, the year most often given counts, and the highest roof.
    height, listed = np.zeros(len(found)), np.zeros(len(found), bool)
    tops = np.where(rows["height"] > 0, rows["height"], rows["storeys"] * 3.1 + 1.5 * (rows["storeys"] > 0))
    np.maximum.at(height, house, tops[row])
    np.logical_or.at(listed, house, rows["listed"][row])
    best: dict[int, dict[tuple[int, int, int], int]] = {}
    for h, r in zip(house.tolist(), row.tolist(), strict=True):
        if rows["year"][r]:
            key = (int(rows["year"][r]), int(rows["low"][r]), int(rows["high"][r]))
            votes = best.setdefault(h, {})
            votes[key] = votes.get(key, 0) + 1
    rng = np.random.default_rng(seed)
    part, within = Terraces(seed).at(*spots.T), Terraces(seed + 1).at(*spots.T)
    starts = np.zeros(len(found), int)
    for i, outline in enumerate(found):
        if outline.name.split(".")[0] in years:
            starts[i] = years[outline.name.split(".")[0]]
            continue
        year = today.started(outline.tags, today.dice(outline.name))
        if year is None and i in best:
            key = max(best[i], key=lambda k: (best[i][k], k))
            year = _drawn(key, float(part[i]), outline.middle, bool(listed[i]), growth, rng)
        # An old map shows an earlier house where such a tall one stands now.
        if year and not listed[i] and any(height[i] > top and year < until for until, top in TALL):
            year = int(REBUILT[0] + part[i] * (REBUILT[1] - REBUILT[0]))
        starts[i] = year or 0
    _from_homes(starts, shapes, spots, height, part, within, growth, data_dir)
    out = []
    for i, outline in enumerate(found):
        own = today.number(outline.tags.get("height")) or (today.number(outline.tags.get("building:levels")) or 0) * 3.2 + 1.0
        top = float(height[i]) or (own if own > 2.5 else 0.0)
        # The height of a church is that of its steeple, and its outline holds the nave too.
        top = min(top, NAVE) if outline.tags["building"] in ("church", "chapel") else top
        out.append(House(outline.name, outline.tags, outline.shape, *spots[i].tolist(), int(starts[i]), top, bool(listed[i])))
    return out


def _drawn(key: tuple[int, int, int], part: float, at: shapely.Point, listed: bool, growth: Growth, rng: np.random.Generator) -> int:
    """A year for a house. One from an old map is spread over the years that the map leaves open."""
    year, low, high = key
    if (low, high) not in FROM_MAPS:
        return year + int(rng.integers(-2, 3)) if year % 10 == 0 and 1700 < year < 1990 else year
    if low == 1880:
        return _victorian(part, at, listed, growth)
    return int((low + part * (high - low)) // 4 * 4)


def _victorian(part: float, at: shapely.Point, listed: bool, growth: Growth) -> int:
    """A year for a house that stood by 1899: after the town had reached its place, and seldom before 1760."""
    reached = growth.year(at) or 1860
    first = max(reached, 1700 if listed else 1760)
    last = max(first + 8, 1850 if listed else 1898)
    # In the middle most of what was old in 1890 had been built again by then.
    if reached < 1600 and not listed:
        first = 1835
    return int((first + part * (last - first)) // 4 * 4)


def _from_homes(starts: np.ndarray, shapes: np.ndarray, spots: np.ndarray, height: np.ndarray, part: np.ndarray, within: np.ndarray, growth: Growth, data_dir: Path) -> None:
    """Share out the ages of each area's homes among its houses without a year."""
    lock = city.lock(voa_build_period.SOURCE_ID)
    homes = voa_build_period.homes(lock, data_dir)
    areas = [(code, place.plane(shape)) for code, shape in voa_build_period.areas(lock, data_dir) if code in homes]
    house, area = shapely.STRtree([shape for _, shape in areas]).query(shapely.points(spots), predicate="within")
    size = shapely.area(shapes) * np.maximum(1, np.round(np.where(height > 0, height, 7) / 3.1 - 0.5)) / 110
    size = np.where(size < 1.8, 1.0, size)
    ends = np.array([last for _, last in voa_build_period.PERIODS])
    firsts = np.array([first or 0 for first, _ in voa_build_period.PERIODS])
    for a in np.unique(area):
        mine = house[area == a]
        left = homes[areas[a][0]].copy()
        dated = mine[starts[mine] > 0]
        np.subtract.at(left, np.minimum(np.searchsorted(ends, starts[dated]), len(ends) - 1), size[dated])
        open_ = mine[starts[mine] == 0]
        if not len(open_):
            continue
        left = np.maximum(left, 0)
        if left.sum() == 0:
            left = homes[areas[a][0]] + 1e-6
        order = open_[np.argsort(part[open_])]
        # How far along the list of the area's homes each house lies.
        along = (np.cumsum(size[order]) - size[order] / 2) / size[order].sum()
        period = np.searchsorted(np.cumsum(left) / left.sum(), along)
        for i, p in zip(order.tolist(), np.minimum(period, len(ends) - 1).tolist(), strict=True):
            if firsts[p]:
                starts[i] = int(firsts[p] + within[i] * (ends[p] - firsts[p]))
            else:
                starts[i] = _victorian(float(within[i]), shapely.Point(spots[i]), False, growth)
    starts[starts == 0] = 1935


def _look(house: House, rng: np.random.Generator) -> tuple[str, str, float]:
    """A kind, how its roof is, and its height where nobody measured it."""
    area, year, use = house.shape.area, house.start, house.tags["building"]
    home = area < 190 or use in today.HOUSES
    height = house.height or (7.8 if home else 9.5 if use in today.HALLS else 12.0) + float(rng.uniform(-1, 1))
    if use in today.CHURCHES:
        return "church", "sloped", max(height, 9)
    if height > TOWER and year > 1955:
        return "glass" if rng.random() < 0.55 else "slab", "flat", height
    if (area > 900 and height < 13 and year > 1850) or use in ("industrial", "warehouse", "hangar", "greenhouse"):
        return "hall", "flat", height
    if height < 3.6:
        return "hall", "flat", height
    if year < 1667:
        return "timbered", "sloped", height
    if year < 1840:
        return "georgian", "sloped", height
    central = np.hypot(house.x, house.y) < 3600
    if year < 1919:
        return ("portland" if central and area > 260 and height > 13 and year > 1865 else "victorian"), "sloped" if home or rng.random() < 0.5 else "steep", height
    if year < 1946:
        return ("semi" if home else "portland" if central and height > 14 else "council"), "sloped" if home or rng.random() < 0.4 else "flat", height
    if home and height < 11.5:
        return "semi" if rng.random() < 0.5 else "council", "sloped" if year < 1960 or rng.random() < 0.75 else "flat", height
    throw = rng.random()
    if year > 1980 and height > 16 and central:
        return ("glass" if throw < 0.45 else "portland" if throw < 0.65 else "slab"), "flat", height
    return "council" if throw < 0.62 else "slab", "sloped" if height < 13 and rng.random() < 0.5 else "flat", height


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today."""
    looks = [_look(h, today.dice(h.name + "look")) for h in found]
    out = []
    for group in _joined(found, looks):
        first = found[group[0]]
        kind, roof, _ = looks[group[0]]
        height = float(np.median([looks[i][2] for i in group]))
        out += _drawn_as(_outline([found[i].shape for i in group], far=np.hypot(first.x, first.y) > MIDDLE), kind, roof, height, first)
    return out


def _joined(found: list[House], looks: list[tuple[str, str, float]], middle: float = MIDDLE) -> list[list[int]]:
    """Houses more than `middle` metres out that touch and are alike, as groups. Every other house is a group of its own."""
    shapes = np.array([h.shape for h in found], dtype=object)
    can = np.array([np.hypot(h.x, h.y) > middle and h.shape.area < 260 and look[0] in ("georgian", "victorian", "semi", "council") for h, look in zip(found, looks, strict=True)])
    alike = np.array([zlib.crc32(f"{look[0]}{h.start // 12}".encode()) for h, look in zip(found, looks, strict=True)])
    tall = np.array([look[2] for look in looks])
    spots = np.flatnonzero(can)
    a, b = shapely.STRtree(shapes[spots]).query(shapes[spots], predicate="dwithin", distance=0.4)
    a, b = spots[a], spots[b]
    keep = (a < b) & (alike[a] == alike[b]) & (np.abs(tall[a] - tall[b]) < 2.2)
    parent = list(range(len(found)))
    size = shapely.area(shapes).tolist()

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, j in zip(a[keep].tolist(), b[keep].tolist(), strict=True):
        i, j = root(i), root(j)
        if i != j and size[i] + size[j] < JOINED:
            parent[j] = i
            size[i] += size[j]
    groups: dict[int, list[int]] = {}
    for i in range(len(found)):
        groups.setdefault(root(i), []).append(i)
    return list(groups.values())


def _outline(shapes: list[shapely.Polygon], far: bool) -> list[shapely.Polygon]:
    """One outline for a row of houses. Far out it is a plain rectangle where that comes close."""
    whole = shapes[0] if len(shapes) == 1 else shapely.union_all(shapely.buffer(shapes, 0.35, join_style="mitre")).buffer(-0.35, join_style="mitre")
    out = []
    for part in place.polygons(whole):
        if part.area < 14:
            continue
        if far and part.area < JOINED * 1.2:
            box = shapely.Polygon(box_around(part))
            if part.area > 0.78 * box.area:
                # The same ground, without the corners of porches and back rooms.
                part = shapely.affinity.scale(box, *(2 * [float(np.sqrt(part.area / box.area))]))
        outline = clean(part, 1.3 if far else 0.5)
        if outline is not None and outline.area > 14:
            out.append(outline)
    return out


def _drawn_as(outlines: list[shapely.Polygon], kind: str, roof: str, height: float, house: House) -> list[Building]:
    out = []
    seed = int(today.dice(house.name).integers(1, 32000))
    for outline in outlines:
        building = Building(outline, kind, height, house.start, place.NOW, seed=seed)
        if roof == "sloped":
            building = roofed(building, 1.1 if kind == "church" else 0.7)
        elif roof == "steep":
            building = mansard(building, 1.8, 3.2) if height > 8 else roofed(building, 0.6)
        # Heights reach to the top of the roof.
        building.height = max(building.height - building.rise * 0.9, 2.6)
        out.append(building)
    return out
