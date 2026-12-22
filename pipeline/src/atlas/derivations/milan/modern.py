"""Today's buildings of Milan with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. The rest take one from Istat's census of 2011, which counts
the homes of each census section by the period they were built in. The census puts everything before 1919 in one period,
so those take a year between the time the city reached their place (drawn by hand) and 1918. Their heights are those of the
city's own survey of 2020 (importers/milan_dbt.py), and satellites give them outside the commune.

The houses before today's stand on today's lots. Their share of the lots follows the city's fortunes (`occupied` in
geography.yaml). All of them end when the Goths sacked the city in 539 and when Barbarossa had it pulled down in 1162, and
many of those whose lots were built on again after the war end with the bombs of 1943.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import prep

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.naples.modern import CENSUS, share
from atlas.derivations.rome.modern import Census
from atlas.fetch import raw_path
from atlas.importers import istat_2011, milan_dbt

# The Roman conquest and the town with full rights, the sack by the Goths, the commune, the city pulled down, the end of the
# dukes, the kingdom of Italy, the end of the First World War and the bombs.
CONQUEST, TOWN, GOTHS, COMMUNE, RAZED, SPAIN, ITALY, WAR, BOMBS = -221, -48, 539, 1050, 1162, 1535, 1862, 1919, 1943
# After these years nobody built for a while: until so many years later at the earliest and at the latest.
EMPTY = {GOTHS: (15, 120), RAZED: (4, 30), BOMBS: (4, 16)}
# How often a house on a lot of the old city that was built on again after the war had been bombed.
BOMBED = 0.55
# Today's lots that are larger had several houses before.
LOT = 210
# A house before today's lasted about so many years, if no war took it first.
LASTS = (90, 280)
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 45
# Farther than this many metres from the middle, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((3_200, 0.45, 16), (5_500, 0.9, 40), (8_500, 1.5, 60), (99_000, 2.2, 90))
# Floors of each kind of ordinary house: the fewest and the most.
FLOORS = {"hut": (1, 1), "house": (1, 2), "domus": (1, 2), "insula": (2, 3), "cotto": (2, 3), "milanese": (2, 4), "umbertine": (3, 5), "flats": (4, 8)}
# How often each kind has a sloping roof of tiles.
SLOPED = {"church": 1, "villa": 0.85, "hut": 1, "house": 0.97, "domus": 0.95, "insula": 0.95, "cotto": 0.97, "milanese": 0.96, "umbertine": 0.85, "flats": 0.5, "hall": 0.12}


def outlines(rows: list[Outline]) -> list[Outline]:
    """Today's buildings, simpler the farther they are from the middle."""
    out = []
    for row in rows:
        far = max(abs(row.middle.x), abs(row.middle.y))
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def measured(rows: list[Outline], shapes: Path, table: Path) -> np.ndarray:
    """The height of each building in the city's survey: that under which half of its ground lies. Zero outside the commune."""
    volumes = [v for v in milan_dbt.read(shapes, table) if v.height > 2]
    walls = shapely.make_valid(_plane([v.shape for v in volumes]))
    highs = np.array([v.height for v in volumes])
    outlines_ = np.array([r.shape for r in rows], dtype=object)
    house, volume = shapely.STRtree(walls).query(outlines_, predicate="intersects")
    shared = shapely.area(shapely.intersection(outlines_[house], walls[volume]))
    order = np.lexsort((highs[volume], house))
    house, volume, shared = house[order], volume[order], shared[order]
    out = np.zeros(len(rows))
    starts = np.flatnonzero(np.r_[True, house[1:] != house[:-1]])
    for a, b in zip(starts, np.r_[starts[1:], len(house)], strict=True):
        whole = np.cumsum(shared[a:b])
        # A corner of the house next door is no measurement.
        if whole[-1] > 0.35 * rows[house[a]].shape.area:
            out[house[a]] = highs[volume[a + int(np.searchsorted(whole, whole[-1] / 2))]]
    return out


def _plane(shapes: list[shapely.Polygon]) -> np.ndarray:
    """Shapes of the city's survey on the plane of the city."""
    found = np.array(shapes, dtype=object)
    points = shapely.get_coordinates(found)
    lon, lat = transform(milan_dbt.CRS, "EPSG:4326", points[:, 0], points[:, 1])
    return shapely.set_coordinates(found, np.column_stack(place.to_plane(np.array(lon), np.array(lat))))


def kind_of(year: int, rng: np.random.Generator) -> str:
    """The house style of an ordinary house of a year."""
    if year < CONQUEST:
        return "hut"
    if year < TOWN:
        return "house"
    if year < GOTHS:
        throw = rng.random()
        return "domus" if throw < 0.3 else "insula" if throw < 0.5 else "house"
    if year < COMMUNE:
        return "house"
    if year < SPAIN:
        return "cotto"
    if year < ITALY:
        return "milanese"
    return "umbertine" if year < 1935 else "flats"


def looks(tags: dict[str, str], area: float, year: int, *, high: float, mean: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today.

    `high` is its height in the city's survey and `mean` the mean height of the houses of its hectare that satellites saw in 2018,
    or 0 where there is none.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(8 + area**0.5 * 0.35, 22)
    elif use in SMALL or area < 30:
        kind, height = "hall", 3.0
    elif area > 1200 and year < WAR and use not in HALLS:
        # Convents, hospitals and barracks around their courts.
        kind, height = "cotto" if year < SPAIN else "milanese", 4.4 * rng.integers(2, 4) + 1.0
    elif use in HALLS or (area > 2600 and use not in ("apartments", "residential", "yes")):
        kind, height = "hall", rng.uniform(6, 11)
    elif use in HOUSES or (area < 130 and year > 1900 and max(mean, high) < 9):
        kind, height = "villa", rng.uniform(5, 8)
    else:
        kind = kind_of(year, rng)
        low, high_ = FLOORS[kind]
        height = (3.9 if kind in ("milanese", "umbertine") else 3.2) * rng.integers(low, high_ + 1) + 1.0
        if mean > 0 and year > 1935:
            height = float(np.clip(mean * rng.uniform(0.75, 1.3), 5, 45))
    if levels and levels < 60:
        height = levels * (3.7 if year < 1935 else 3.1) + 1.0
    if high > 2.5:
        height = high
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 260 and not number(tags.get("min_height")):
        height = tagged
    if kind == "hall" and height > 16:
        kind = "flats" if year >= WAR else kind_of(year, rng)
    if height > 48 and year > 1980:
        kind = "glass"
    return kind, float(height)


def towered(house: Building, rng: np.random.Generator, chance: float) -> Building:
    """A house of the time of the commune as a tower of a noble family, with this chance."""
    if not COMMUNE <= house.start < 1330 or rng.random() >= chance:
        return house
    shape = house.shape
    if shape.area > 100:
        shape = max(halves(shapely.Polygon(shape.exterior), 60, 0.0, rng), key=lambda p: -abs(p.area - 55), default=shape)
        shape = shapely.geometry.polygon.orient(shape) if shape.geom_type == "Polygon" else house.shape
    return Building(shape, "tower", float(rng.triangular(18, 26, 42)), house.start, house.end, seed=int(rng.integers(1, 32000)))


def before(shape: shapely.Polygon, start: int, end: int, fires: list[int], occupied: tuple[np.ndarray, np.ndarray], rng: np.random.Generator) -> Iterator[Building]:
    """The houses on a lot from when the city reached it until today's building. A sack ends them, and in the lean centuries some
    lots stand empty."""
    lot = clean(shapely.Polygon(shape.exterior), 1.0) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.75, 0.6, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT * 1.4 else [lot]
    years, shares = occupied
    for piece in pieces:
        rank = rng.random()
        first = start + int(rng.integers(0, 8))
        while end - first >= 8:
            until = end if end - first < LASTS[1] else first + int(rng.integers(*LASTS))
            for fire in fires:
                if first < fire < until:
                    until = fire
            if np.interp((first + until) / 2, years, shares) > rank:
                kind = kind_of(first, rng)
                low, high = FLOORS.get(kind, (2, 3))
                height = (3.2 if first < SPAIN else 3.8) * rng.uniform(low, high + 0.4)
                house = Building(shapely.geometry.polygon.orient(piece), kind, height, first, until, seed=int(rng.integers(1, 32000)))
                yield towered(roofed(house, 0.38) if SLOPED.get(kind, 0.9) > rng.random() else house, rng, 0.035)
            first = until + (int(rng.integers(*EMPTY[until])) if until in fires else 0)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, census: Census, highs: np.ndarray, seed: int = 1919) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    lon, lat = place.to_globe(x, y)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    counted = census.years(census.find(np.array(east), np.array(north)), [r.name for r in rows])
    means = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=12)
    old = prep(place.area(geography["old"]))
    occupied = share(geography)
    out: list[Building] = []
    for row, drawn, mean, high in zip(rows, counted.tolist(), means.tolist(), highs.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        in_old = old.contains(middle)
        if in_old and reached is None:
            reached = 1600
        if known:
            year = known
        elif drawn >= CENSUS:
            year = drawn
        elif reached is None:
            year = int(own.integers(1780, CENSUS))
        elif in_old:
            # Few houses inside the last walls are older than the 17th century, and most are of the 19th.
            first = max(reached, 1450)
            year = int(own.triangular(first, max(first + 1, 1850), max(first + 2, CENSUS)))
        else:
            first = max(reached, 1700)
            year = int(own.integers(first, max(first + 1, CENSUS)))
        if reached is not None:
            reached = min(reached, year)
        fires = [fire for fire in (GOTHS, RAZED) if year > fire]
        if in_old and BOMBS < year < 1968 and own.random() < BOMBED:
            fires.append(BOMBS)
        kind, height = looks(tags, shape.area, year, high=high, mean=mean, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.42 if kind == "church" else 0.36) if own.random() < SLOPED.get(kind, 0) else building)
        if kind == "hall" or shape.area < 40 or reached is None or reached >= year - 8:
            continue
        out += before(shape, reached, year, fires, occupied, own)
    return out


def files(data_dir: Path, lock) -> tuple[Path, Path]:
    return tuple(raw_path(data_dir, lock.get(name).sha256) for name in (milan_dbt.SHAPES_FILE, milan_dbt.TABLE_FILE))
