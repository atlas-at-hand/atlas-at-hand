"""Today's buildings of Philadelphia, Camden and the suburbs: outlines and heights from OpenStreetMap, years from the census.

The city's own records of when each house was built are not open data (sources/philadelphia.yaml says why), so the
years are estimates. The Census Bureau asks people when their home was built and gives the answers by decade for each
block group, a few streets with some hundred homes (importers/acs_housing_age.py). They are shared out among the
buildings there, row by row. All homes from before 1940 are one period, and inside it the year comes from when the city
reached the place (`growth` in content/philadelphia/geography.yaml). Offices, halls and other buildings without homes
take theirs from the satellites (city/built.py) or from their age of building. Rows of alike houses outside the
middle are joined as London's are.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.london import modern as london
from atlas.derivations.mexico_city.work import spread
from atlas.derivations.washington.fabric import Reach
from atlas.importers import acs_housing_age
from atlas.importers.osm import Feature

# Garages and sheds are left out, and so is anything smaller than this many square metres near the middle and beyond.
SMALLEST, OUTER = (26, 4500), 45
# A building at least this many metres tall is an office or a block of flats of the age of lifts. Those of the business
# district (metres from City Hall) were built in the first years or the second, and those elsewhere in the second.
TALL, DISTRICT, TOWERS = 38, 1100, ((1900, 1932), (1956, 1992))
# Satellites saw the ground built from 1975 on, and a later year from them is trusted for a building without homes.
SATELLITES = 1980
# A building with a larger footprint than this many square metres and without a tag that says homes is not a home.
LARGE = 420
# The first years of works, shops and halls, which came after the houses around them, and of those where no houses stood.
WORKS, OUTSIDE = (1880, 1965), (1946, 1976)
# A block of flats with at least so many square metres of ground or so many metres high, and an office or a hall that is
# larger than the second pair, hardly stands from before these years.
BLOCK_OF_FLATS, LARGE_FLATS = (650, 17), 1895
BIG, LARGE_WORKS = (2200, 19), 1902
# Rows older than this stand under gables, and later ones under flat roofs.
GABLES = 1862
# Few of the houses that stood before this year still stand, and those that do have a landmark or a year of their own.
OLDEST = 1745
# The parts that the drawing of the houses is split into, for as many processes as there are.
TASKS = 64


@dataclass
class Homes:
    """The census's block groups with the number of homes of each period."""

    shapes: list
    counts: list[np.ndarray]


def _homes(data_dir: Path) -> Homes:
    lock = city.lock(acs_housing_age.SOURCE_ID)
    counts = acs_housing_age.homes(lock, data_dir)
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    window = shapely.box(lon[0], lat[0], lon[1], lat[1])
    found = [(place.plane(shape), counts[number]) for number, shape in acs_housing_age.areas(lock, data_dir)
             if number in counts and counts[number].sum() > 0 and shape.intersects(window)]
    return Homes([s for s, _ in found], [c for _, c in found])


def houses(features: list[Feature], taken: set[str], geography: dict, data_dir: Path, fixed: dict[str, int], seed: int = 1682) -> tuple[list[london.House], np.ndarray]:
    """Today's buildings with their years and heights, and how high the satellites saw each one's hectare."""
    parts = [f for f in features if "building" in f.tags]
    outlines = [o for part in spread(lambda n: today.outlines(parts[n::TASKS], taken), TASKS) for o in part]
    found = [o for o in outlines if o.tags["building"] not in today.SMALL
             and o.shape.area >= (SMALLEST[0] if np.hypot(*o.middle.coords[0]) < SMALLEST[1] else OUTER)]
    shapes = np.array([o.shape for o in found], dtype=object)
    spots = shapely.get_coordinates(shapely.centroid(shapes))
    tags = [o.tags for o in found]
    height = np.array([today.number(t.get("height")) or (today.number(t.get("building:levels")) or 0) * 3.2 + 1.0 for t in tags])
    height[height < 2.6] = 0
    area = shapely.area(shapes)
    home = np.array([t["building"] in today.HOUSES | {"apartments", "residential", "dormitory", "townhouse"} or (t["building"] == "yes" and a < LARGE and not t.get("shop") and not t.get("amenity"))
                     for t, a in zip(tags, area.tolist(), strict=True)])
    reached, _ = Reach(geography["growth"], geography["ribbons"], 90.0).years(spots)
    seen = built.years(built.shares(data_dir, *spots.T), np.array(_each(lambda i: today.dice(found[i].name).random(), len(found))))
    part, within = london.Terraces(seed).at(*spots.T), london.Terraces(seed + 1).at(*spots.T)
    middle = np.array(place.spot(geography["city_hall"]))
    works = [(place.year(w["from"]), place.year(w["to"]), prep(place.area(w["area"]))) for w in geography["works"]]
    away = np.hypot(*(spots - middle).T)

    def started(i: int) -> int:
        """The year of a building that has one before the census is asked, or 0."""
        outline = found[i]
        own = today.dice(outline.name)
        year = fixed.get(outline.name.split(".")[0]) or today.started(tags[i], own)
        if year is None and height[i] >= TALL and tags[i]["building"] not in today.CHURCHES:
            first = away[i] < DISTRICT and height[i] < 125 and own.random() < 0.5
            year = int(seen[i]) if not first and seen[i] > SATELLITES + 12 else int(own.integers(*TOWERS[0 if first else 1]))
        elif year is None and not home[i]:
            work = next(((a, b) for a, b, ground in works if ground.contains(outline.middle)), None)
            if seen[i] > SATELLITES:
                year = int(seen[i])
            else:
                year = int(own.integers(max(work[0], WORKS[0]), min(work[1], WORKS[1]))) if work else _works(reached[i], tags[i], own, area[i] > BIG[0] or height[i] > BIG[1])
        return year or 0

    starts = np.array(_each(started, len(found)), int)
    _from_homes(starts, area, spots, height, part, within, home, reached, _homes(data_dir))
    out = [london.House(o.name, o.tags, o.shape, *spots[i].tolist(), int(starts[i]), float(height[i]), bool(home[i])) for i, o in enumerate(found)]
    return out, built.heights(data_dir, *spots.T)


def _each(task: Callable[[int], object], count: int) -> list:
    """task(i) for every building, in order, spread over the processes."""
    size = -(-count // TASKS)
    return [value for part in spread(lambda n: [task(i) for i in range(n * size, min((n + 1) * size, count))], TASKS) for value in part]


def _works(reached: float, tags: dict[str, str], rng: np.random.Generator, large: bool) -> int:
    """A year for a building without homes that stood before the satellites: after the houses around it."""
    first = max(WORKS[0], int(reached) + 10) if np.isfinite(reached) else OUTSIDE[0]
    if tags["building"] in today.CHURCHES:
        # Churches went up with their quarter.
        first = min(first, 1935)
        return int(rng.integers(max(1840, first - 30), first + 5))
    first = max(first, LARGE_WORKS) if large else first
    return int(rng.integers(min(first, WORKS[1] - 10), WORKS[1])) if np.isfinite(reached) else int(rng.integers(*OUTSIDE))


def _before_the_census(reached: float, throw: float, flats: bool) -> int:
    """A year before 1940: soon after the city reached the place, or in the old town some time in the century after it."""
    if flats or not np.isfinite(reached):
        return int(LARGE_FLATS + throw * (1939 - LARGE_FLATS))
    first = max(reached, OLDEST)
    # Most of the old town was built again in the 19th century, and the rows farther out still stand as they were built.
    spread = 95 if reached < 1800 else 55 if reached < 1845 else 26
    return int(min(first + spread * throw**0.8, 1939))


def _from_homes(starts: np.ndarray, area: np.ndarray, spots: np.ndarray, height: np.ndarray, part: np.ndarray, within: np.ndarray, home: np.ndarray, reached: np.ndarray, homes: Homes) -> None:
    """Share out the ages of each block group's homes among its buildings without a year, by how many homes each has room for."""
    group, house = shapely.STRtree(shapely.points(spots)).query(homes.shapes, predicate="contains")
    size = np.maximum(1, area * np.maximum(1, np.round(np.where(height > 0, height, 7) / 3.1 - 0.4)) / 130)
    flats = (area >= BLOCK_OF_FLATS[0]) | (height >= BLOCK_OF_FLATS[1])
    firsts = np.array([first or 0 for first, _ in acs_housing_age.PERIODS])
    ends = np.array([last for _, last in acs_housing_age.PERIODS])
    for g in np.unique(group):
        mine = house[group == g]
        left = homes.counts[g].copy()
        dated = mine[(starts[mine] > 0) & home[mine]]
        np.subtract.at(left, np.minimum(np.searchsorted(ends, starts[dated]), len(ends) - 1), size[dated])
        open_ = mine[starts[mine] == 0]
        if not len(open_):
            continue
        left = np.maximum(left, 0)
        left = left if left.sum() > 0 else homes.counts[g]
        # Large blocks of flats are younger than the rows, so the smallest buildings take the oldest homes.
        order = open_[np.argsort(part[open_] + 0.25 * np.log(size[open_]))]
        along = (np.cumsum(size[order]) - size[order] / 2) / size[order].sum()
        period = np.minimum(np.searchsorted(np.cumsum(left) / left.sum(), along), len(ends) - 1)
        for i, p in zip(order.tolist(), period.tolist(), strict=True):
            starts[i] = int(firsts[p] + within[i] * (ends[p] - firsts[p])) if firsts[p] else _before_the_census(float(reached[i]), float(within[i]), bool(flats[i]))
    for i in np.flatnonzero(starts == 0).tolist():
        starts[i] = _before_the_census(float(reached[i]), float(within[i]), bool(flats[i]))


def look(house: london.House, usual: float, zones: dict, rng: np.random.Generator) -> tuple[str, str, float]:
    """A kind, how its roof is, and its height where nobody measured it."""
    area, year, use = house.shape.area, house.start, house.tags["building"]
    height = house.height or (7.5 if house.listed else 8.5 if use in today.HALLS else max(usual * 1.3, 9.0)) + float(rng.uniform(-0.8, 0.8))
    if use in today.CHURCHES:
        return "church", "sloped", min(max(height, 10), 16)
    if height >= TALL:
        return ("portland" if year < 1935 else "glass" if year > 1982 and rng.random() < 0.65 else "slab"), "flat", height
    if (area > 1100 and height < 13 and not house.listed) or use in ("industrial", "warehouse", "hangar", "parking") or height < 3.2:
        return "hall", "flat", height
    if house.listed and area < 700:
        if zones["rows"].contains(shapely.Point(house.x, house.y)) and year < 1965:
            return "rowhouse", "sloped" if year < GABLES else "flat", min(height, 16)
        if year < 1945:
            return ("wooden" if rng.random() < 0.35 else "semi"), "sloped", min(height, 11)
        return "semi", "sloped" if year < 1990 or rng.random() < 0.6 else "flat", height
    if house.listed:
        return ("council" if year < 1970 or rng.random() < 0.5 else "slab"), "flat", height
    if year < 1940:
        return ("rowhouse" if area < 900 or rng.random() < 0.5 else "portland"), "flat", height
    return ("slab" if rng.random() < 0.5 else "council"), "flat", height


def buildings(found: list[london.House], usual: np.ndarray, geography: dict) -> list[Building]:
    """Everything that stands today. Alike houses that touch, outside the middle, are drawn as one."""
    zones = {"rows": prep(shapely.union_all([place.area(a) for a in geography["rows"]]))}
    looks = _each(lambda i: look(found[i], float(usual[i]), zones, today.dice(found[i].name + "look")), len(found))
    # London's rule joins its own kinds of row house, so Philadelphia's go under the name of one of them there.
    named = [("victorian", roof, height) if kind == "rowhouse" else (kind, roof, height) for kind, roof, height in looks]
    groups = london._joined(found, named)

    def drawn(n: int) -> list[Building]:
        out = []
        for group in groups[n::TASKS]:
            first = found[group[0]]
            kind, roof, _ = looks[group[0]]
            height = float(np.median([looks[i][2] for i in group]))
            shapes = london._outline([found[i].shape for i in group], far=np.hypot(first.x, first.y) > london.MIDDLE)
            # `listed` says whether London protects a house, and here whether it is a home.
            out += london._drawn_as(shapes, kind, roof, height, replace(first, listed=False))
        return out

    return [building for part in spread(drawn, TASKS) for building in part]
