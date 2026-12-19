"""Today's buildings of Madrid, with the years they were built.

Inside the seven municipalities of the cadastre (importers/catastro.py), outlines, years and floors are the cadastre's.
A building's height is that of the parts that make up most of it, and its lower parts, such as the shops that cover a
yard, are drawn as a building of their own. The cadastre writes a round year, such as 1900, for many old houses whose
exact year it does not know; those take a year between the time the town reached their place and that round year. Beyond
the seven municipalities, outlines come from OpenStreetMap and years from satellites (city/built.py).
"""

from __future__ import annotations

import pickle
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from scipy.spatial import cKDTree

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.fetch import raw_path
from atlas.importers import catastro
from atlas.importers.osm import Feature

# Smaller outlines are sheds, kiosks and garages.
SMALLEST = 16
# Metres per floor, of old houses and of those since 1940, and above the last floor for the roof's edge.
FLOOR, OLD_FLOOR, TOP = 3.1, 3.6, 0.9
# A building's lower parts are drawn apart where they cover more than this share of it.
LOWER = 0.22
# Years that the cadastre writes for old houses it has no year for, and those that are often rounded.
ROUND = 10


@dataclass
class Record:
    """A building of the cadastre on the plane, with the floors of its parts."""

    id: str
    shape: shapely.Geometry
    year: int | None
    use: str
    parts: list[tuple[shapely.Geometry, int]]


def _to_plane(shapes: list) -> np.ndarray:
    """Shapes of the cadastre on the plane, all moved at once."""

    def move(c: np.ndarray) -> np.ndarray:
        lon, lat = transform(catastro.CRS, "EPSG:4326", c[:, 0].tolist(), c[:, 1].tolist())
        return np.column_stack(place.to_plane(np.array(lon), np.array(lat)))

    return shapely.transform(np.array(shapes, dtype=object), move)


def _one(args: tuple[str, Path, tuple[float, float]]) -> list[Record]:
    _, path, middle = args
    buildings, parts = catastro.read(path)
    with place.visit(place.City("madrid", middle[0], middle[1])):
        window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
        grouped: dict[str, list] = {}
        for part in parts:
            if part.floors:
                grouped.setdefault(part.id.split("_part")[0], []).append(part)
        kept = [b for b in buildings if b.condition != "ruin"]
        outlines = _to_plane([b.shape for b in kept])
        inside = shapely.intersects(outlines, window)
        kept, outlines = [b for b, i in zip(kept, inside, strict=True) if i], outlines[inside]
        pieces = [p for b in kept for p in grouped.get(b.id, [])]
        moved = iter(_to_plane([p.shape for p in pieces]).tolist()) if pieces else iter(())
        out = []
        for b, outline in zip(kept, outlines.tolist(), strict=True):
            mine = grouped.get(b.id, [])
            out.append(Record(b.id, outline, b.year, b.use, [(next(moved), p.floors) for p in mine]))
        return out


def records(data_dir: Path, source=catastro) -> list[Record]:
    """The cadastre's buildings on the city's ground. Reading the files takes minutes, so they are kept in data/derived.
    `source` is the importer of a city's files of the cadastre, which all read alike."""
    lock = city.lock(source.SOURCE_ID)
    files = [(d.name, raw_path(data_dir, lock.get(d.name).sha256)) for d in source.DOWNLOADS]
    key = "".join(lock.get(name).sha256[:4] for name, _ in files)
    kept = data_dir / "derived" / f"{place.here().id}-catastro-{key}.pickle"
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    middle = (place.here().lat, place.here().lon)
    with ProcessPoolExecutor(len(files)) as pool:
        out = [r for found in pool.map(_one, [(name, path, middle) for name, path in files]) for r in found]
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(pickle.dumps(out))
    return out


@dataclass
class House:
    """A building of today before its look is chosen."""

    name: str
    shape: shapely.Polygon
    start: int
    floors: int
    use: str
    tags: dict[str, str]
    # The lower parts, with their floors.
    lower: list[tuple[shapely.Polygon, int]]


def _floors(record: Record) -> tuple[int, list[tuple[shapely.Polygon, int]]]:
    """The floors of most of a building, counted down from its highest parts until they cover a third of it, and its lower parts."""
    parts = [(shape, floors) for shape, floors in record.parts if floors > 0 and shape.area > 0.5]
    if not parts:
        return 2, []
    area = max(record.shape.area, 1.0)
    covered, main = 0.0, parts[0][1]
    for shape, floors in sorted(parts, key=lambda p: -p[1]):
        covered += shape.area
        main = floors
        if covered >= area / 3:
            break
    low = [(shape, floors) for shape, floors in parts if floors <= main * 0.5 and floors < main]
    if sum(shape.area for shape, _ in low) < LOWER * area:
        return main, []
    return main, low


def _split(record: Record, main: int, low: list[tuple[shapely.Polygon, int]]) -> tuple[list[shapely.Polygon], list[tuple[shapely.Polygon, int]]]:
    """The outline without its lower parts, and the lower parts joined by their floors."""
    if not low:
        return place.polygons(record.shape), []
    try:
        return _apart(record.shape, low)
    except shapely.errors.GEOSException:
        # A few of the cadastre's parts meet their building's outline at points GEOS cannot node; those keep one height.
        return place.polygons(record.shape), []


def _apart(whole: shapely.Polygon, low: list[tuple[shapely.Polygon, int]]) -> tuple[list[shapely.Polygon], list[tuple[shapely.Polygon, int]]]:
    # The cadastre's parts share their edges, so joining them on a 5 cm grid closes the slivers between them.
    by: dict[int, list] = {}
    for part, floors in low:
        by.setdefault(floors, []).append(part)
    lower = []
    taken = []
    for floors, shapes in by.items():
        joined = shapely.union_all(shapes, grid_size=0.05).intersection(whole, grid_size=0.05)
        taken.append(joined)
        lower += [(p, floors) for p in place.polygons(_opened(joined)) if p.area > 25]
    rest = whole.difference(shapely.union_all(taken, grid_size=0.05).buffer(0.05, join_style="mitre"), grid_size=0.05)
    return place.polygons(_opened(rest)), lower


def _opened(shape: shapely.Geometry) -> shapely.Geometry:
    """Without strips narrower than 80 cm."""
    return shape.buffer(-0.4, join_style="mitre").buffer(0.4, join_style="mitre")


def houses(features: list[Feature], taken: set[str], data_dir: Path, growth: Growth, source=catastro) -> list[House]:
    """Today's houses: the cadastre's, and OpenStreetMap's where the cadastre has none."""
    found = records(data_dir, source)
    osm = [o for o in today.outlines(features, taken)]
    osm_shapes = np.array([o.shape for o in osm], dtype=object)
    tree = shapely.STRtree(osm_shapes)
    out: list[House] = []
    spots = []
    for record in found:
        main, low = _floors(record)
        tall, lower = _split(record, main, low)
        point = record.shape.representative_point()
        near = tree.query(point, predicate="within")
        tags = osm[int(near[0])].tags if len(near) else {"building": "yes"}
        if any(osm[int(i)].name.split(".")[0] in taken for i in near):
            continue
        for k, shape in enumerate(tall):
            outline = clean(shape, 0.4)
            if outline is None or outline.area < SMALLEST:
                continue
            out.append(House(f"{record.id}.{k}", outline, record.year or 0, main, record.use, tags,
                             [(o, f) for o, f in ((clean(s, 0.4), f) for s, f in lower) if o is not None and o.area > 25] if k == 0 else []))
            spots.append(outline.centroid.coords[0])
    # OpenStreetMap's outlines beyond the cadastre's ground, or where it has nothing.
    spots_ = np.array(spots)
    near = cKDTree(spots_).query([o.middle.coords[0] for o in osm], k=1, distance_upper_bound=60)[0]
    own = shapely.STRtree([h.shape for h in out])
    extra = []
    for o, away in zip(osm, near.tolist(), strict=True):
        if o.tags["building"] in today.SMALL or o.shape.area < SMALLEST or o.name.split(".")[0] in taken:
            continue
        if away < 60 and len(own.query(o.shape, predicate="intersects")):
            continue
        if away < 25:
            continue
        extra.append(o)
    if extra:
        x, y = np.array([[o.middle.x, o.middle.y] for o in extra]).T
        seen = built.years(built.shares(data_dir, x, y), np.array([today.dice(o.name).random() for o in extra]))
        heights = built.heights(data_dir, x, y)
        for o, year, high in zip(extra, seen.tolist(), heights.tolist(), strict=True):
            levels = today.number(o.tags.get("building:levels")) or max(1, round((high or 6) / FLOOR))
            out.append(House(o.name, o.shape, today.started(o.tags, today.dice(o.name)) or int(year), int(levels), "", o.tags, []))
    _years(out, growth)
    return out


def _years(found: list[House], growth: Growth) -> None:
    """Years for the houses that have none, and for the old houses whose year the cadastre rounded."""
    known = np.array([h.start for h in found])
    spots = np.array([h.shape.centroid.coords[0] for h in found])
    have = np.flatnonzero(known > 0)
    tree = cKDTree(spots[have])
    for i, house in enumerate(found):
        rng = today.dice(house.name + "year")
        if house.start <= 0:
            _, near = tree.query(spots[i], k=8)
            house.start = int(np.median(known[have][near]))
        if house.start <= 1910 and house.start % ROUND == 0:
            # A round year of the cadastre's: the house was built before it, after the town had reached its place.
            reached = growth.year(shapely.Point(spots[i]))
            first = max(reached if reached is not None else house.start - 40, house.start - 130)
            house.start = int(rng.integers(min(first, house.start - 5), house.start + 6))
        house.start = min(max(house.start, 1100), place.NOW)


def look(house: House, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height in metres, and the pitch of its roof or 0 for a flat one."""
    year, use, floors, area = house.start, house.tags.get("building", "yes"), house.floors, house.shape.area
    storey = OLD_FLOOR if year < 1940 else FLOOR
    height = floors * storey + TOP
    if use in today.CHURCHES:
        return "church", max(height, 10.0), 0.9
    if use in ("industrial", "warehouse", "hangar", "greenhouse", "train_station", "parking") or house.use == "3_industrial":
        return "hall", min(height, 9.0) if floors <= 2 else height, 0.0
    home = use in today.HOUSES or (house.use == "1_residential" and floors <= 3 and area < 400 and year > 1900)
    if year < 1860:
        # Plastered houses of brick and rubble, in ochres and pinks, under red tiles.
        return ("courtyard" if floors <= 2 else "plastered"), height, 0.55
    if year < 1940:
        if home:
            return "villa", height, 0.6
        # The houses of the Ensanche: plaster and brick, with iron balconies.
        return ("umbertine" if rng.random() < 0.7 else "haussmann" if floors >= 5 else "plastered"), height, 0.5 if rng.random() < 0.5 else 0.0
    if home:
        return ("villa" if rng.random() < 0.6 else "semi"), height, 0.55
    if height > 60 and year > 1965:
        return ("glass" if year >= 1985 or rng.random() < 0.4 else "slab"), height, 0.0
    if year < 1980:
        # The blocks of bare brick that housed the newcomers of the 1950s to 1970s.
        if floors <= 6 or rng.random() < 0.5:
            return ("redbrick" if rng.random() < 0.65 else "council"), height, 0.45 if floors <= 4 and rng.random() < 0.5 else 0.0
        return "slab", height, 0.0
    if house.use in ("4_1_office", "4_2_retail") and rng.random() < 0.5:
        return "glass", height, 0.0
    return ("flats" if rng.random() < 0.6 else "redbrick" if rng.random() < 0.5 else "slab"), height, 0.0


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today."""
    out = []
    for house in found:
        rng = today.dice(house.name + "look")
        kind, height, pitch = look(house, rng)
        seed = int(rng.integers(1, 32000))
        building = Building(house.shape, kind, height, house.start, place.NOW, seed=seed)
        if pitch:
            building = roofed(building, pitch)
            building.height = max(building.height - building.rise * 0.6, 2.6)
        out.append(building)
        for shape, floors in house.lower:
            low = (OLD_FLOOR if house.start < 1940 else FLOOR) * floors + 0.6
            out.append(Building(shape, "hall" if kind not in ("courtyard", "plastered", "villa", "semi") else kind, low, house.start, place.NOW, seed=seed))
    return out
