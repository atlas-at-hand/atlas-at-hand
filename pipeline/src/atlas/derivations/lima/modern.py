"""Today's buildings of Lima and Callao, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures. Hardly any has a year or a height. Inside the old walls and in the old towns hand-drawn outlines of the
built city give the year, and elsewhere satellites (city/built.py). Heights are the mean of the houses in each hectare,
seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.derivations.mexico_city.modern import DETAIL, _cleaned, front
from atlas.derivations.mexico_city.work import spread
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-lima-2026"
# The earthquake of 1746 left 25 of 3,000 houses standing. Of the houses of the old city today, this share is older than
# 1900, built between the first two years, and the rest came between the others.
KEPT, COLONIAL, REBUILT = 0.3, (1750, 1900), (1890, 1950, 2010)
# Higher than this only with steel and lifts.
TOWER = 40


def outlines(data_dir: Path, features: list[Feature], taken: set[str], source: str = SOURCE_ID, detail: tuple = DETAIL) -> list[today.Outline]:
    """Every building of today but the landmarks', on the city's plane. Another city gives its own `source`, and its own `detail`
    where its houses are smaller."""
    path = raw_path(data_dir, city.lock(source).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground]
    ids = [(h.record or "").split("@")[0] if h.dataset == "OpenStreetMap" else "" for h in houses]
    shapes = place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms
    jobs = []
    for house, osm, shape in zip(houses, ids, shapes, strict=True):
        own = tags.get(osm, {})
        if osm in taken or own.get("building") in today.LEAVE:
            continue
        own = {**own, "building": own.get("building", "yes")}
        if house.height:
            own.setdefault("height", str(house.height))
        if house.floors:
            own.setdefault("building:levels", str(house.floors))
        jobs.append((house.id, osm, own, shape))
    # Cleaning the outlines takes long, so it is spread over processes, in parts that keep their order.
    size = -(-len(jobs) // 64)
    return [row for part in spread(lambda i: _cleaned(jobs[i * size:(i + 1) * size], detail), 64) for row in part]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, waters, seed: int = 1746) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows])).tolist()
    mean = built.heights(data_dir, x, y).tolist()
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    grown = front(geography["later"], x, y, np.random.default_rng(seed)).tolist()
    # Nothing stood on land won from the sea before it was land.
    won = [waters.land_since(shapely.Point(a, b)) or -9999 for a, b in zip(x.tolist(), y.tolist(), strict=True)]
    size = -(-len(rows) // 64)

    def part(n: int) -> list[Building]:
        span = slice(n * size, (n + 1) * size)
        return [_building(row, drawn, usual, reached, since, old) for row, drawn, usual, reached, since
                in zip(rows[span], seen[span], mean[span], grown[span], won[span], strict=True)]

    return [b for found in spread(part, 64) for b in found]


def _building(row: today.Outline, drawn: int, usual: float, reached: float, since: int, old) -> Building:
    own, in_old = dice(row.name), old.contains(row.middle)
    if known := started(row.tags, own):
        year = known
    elif in_old:
        year = int(own.integers(*COLONIAL)) if own.random() < KEPT else int(own.triangular(*REBUILT))
    else:
        year = drawn if np.isnan(reached) else int(reached)
        # Many houses of the first years of a quarter made way for higher ones.
        if year < 1960 and own.random() < 0.4:
            year = max(drawn, int(own.integers(1962, 2012)))
    # Few buildings were higher than this before 1950, and those few are landmarks.
    if year < 1950 and looks(row, 2000, usual, old=False, rng=dice(row.name + "high"))[1] > 24:
        year = max(drawn, int(own.integers(1955, 2015)))
    year = min(max(year, since + 5 + int(own.integers(0, 15))), place.NOW)
    kind, height = looks(row, year, usual, old=in_old, rng=own)
    return Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))


def looks(row: today.Outline, year: int, usual: float, *, old: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 6) * rng.uniform(0.8, 1.4) / 2.9), 1, 14)) * 2.9 + 0.6
    if area < 80:
        height = min(height, 9)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 20)
    if use in HALLS or (area > 2200 and use in ("yes", "university", "school", "hospital", "industrial", "warehouse")):
        return "hall", min(height, rng.uniform(6, 12))
    if year < 1950:
        # What is higher today came later, but few of its years are known.
        height = min(height, round(rng.uniform(1.6, 4.4)) * 3.6)
    if levels and levels < 80:
        height = levels * 2.9 + 0.8
    if tagged and 2 < tagged < 320:
        height = tagged
    if year < 1900:
        # Houses of adobe and cane around patios, with closed wooden balconies in the old city.
        return ("bayed" if old or rng.random() < 0.4 else "mudbrick"), min(height, 12)
    if year < 1950:
        return ("villa" if use in HOUSES or (height < 8 and not old) else "khedival" if rng.random() < 0.55 else "bayed"), min(height, 18)
    if height > TOWER and year > 1965:
        return ("glass" if rng.random() < 0.45 else "slab"), height
    if height > 15:
        return ("flats" if rng.random() < 0.6 else "slab"), height
    # Houses that their owners built of brick and concrete and raised floor by floor, bare or painted.
    throw = rng.random()
    return ("redbrick" if throw < 0.4 else "painted" if throw < 0.85 else "dusty"), height
