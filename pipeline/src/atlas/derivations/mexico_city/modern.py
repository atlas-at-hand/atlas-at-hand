"""Today's buildings of Mexico City, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures. Hardly any has a year or a height. In the old city and the quarters of before 1950 hand-drawn outlines give
the year, and elsewhere satellites (city/built.py). Heights are the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import box_around, halves
from atlas.derivations.city.lots import outlines as reached
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.derivations.mexico_city.work import spread
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-mexico-city-2026"
# Smaller outlines are sheds, stairs and scraps of larger ones. Larger ones without a name are whole rows of houses.
SMALLEST, LARGEST, ROW = 44, 800, 300
# Further out, outlines lose the corners that do not show, and sheds are left out: metres from the middle, tolerance, and the smallest area.
DETAIL = ((4_000, 1.0, SMALLEST), (8_000, 2.0, 65), (99_000, 3.0, 95))
# In the old city most houses of today came after the first of these years and before the last.
REBUILT = (1880, 1945, 2005)
# Many colonial houses still stand in the old city, most of the 18th and 19th centuries.
KEPT = 0.3
# Higher than this only with steel and lifts.
TOWER = 42


def outlines(data_dir: Path, features: list[Feature], taken: set[str], source_id: str = SOURCE_ID, detail: tuple = DETAIL) -> list[today.Outline]:
    """Every building of today but the landmarks', on the city's plane, from the Overture extract of `source_id`."""
    path = raw_path(data_dir, city.lock(source_id).get(overture.FILE).sha256)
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


def _cleaned(jobs: list[tuple], detail: tuple = DETAIL) -> list[today.Outline]:
    out = []
    for name, osm, own, shape in jobs:
        for part, piece in enumerate(place.polygons(shape)):
            middle = piece.centroid
            far = max(abs(middle.x), abs(middle.y))
            tolerance, smallest = next((t, s) for reach, t, s in detail if far < reach)
            if piece.area < smallest or far > place.HALF * 0.985:
                continue
            for at, lot in enumerate(_lots(piece, named=bool(own.get("name")), name=f"{name}.{part}", tolerance=tolerance)):
                out.append(today.Outline(f"{osm or name}.{part}.{at}", own, lot, lot.centroid))
    return out


def _lots(shape: shapely.Polygon, *, named: bool, name: str, tolerance: float = 1.0) -> list[shapely.Polygon]:
    """The outline with few corners, or several houses where it is as large as a row of them."""
    if shape.area > LARGEST and not named:
        box = box_around(shape)
        deep = min(np.hypot(*(box[1] - box[0])), np.hypot(*(box[2] - box[1])))
        # A wide one is a hall.
        if deep < 46:
            return [lot for piece in halves(shape, ROW, 0.0, dice(name)) if (lot := clean(piece, tolerance)) is not None and lot.area > SMALLEST]
    outline = clean(shape, tolerance)
    if outline is None:
        return []
    if shape.area < 700 and len(outline.exterior.coords) > 5:
        box = shapely.Polygon(box_around(outline))
        if outline.area > 0.82 * box.area:
            # As large as the outline itself.
            part = (outline.area / box.area) ** 0.5
            outline = shapely.geometry.polygon.orient(shapely.affinity.scale(box, part, part))
    return [outline]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, dry, seed: int = 1870) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows])).tolist()
    mean = built.heights(data_dir, x, y).tolist()
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    grown = front(geography["later"], x, y, np.random.default_rng(seed)).tolist()
    # Nobody built on the lake's bed before it was dry.
    dried = [since or -9999 for since in dry.many(x, y)]
    size = -(-len(rows) // 64)

    def part(n: int) -> list[Building]:
        span = slice(n * size, (n + 1) * size)
        return [_building(row, drawn, usual, reached_at, since, old) for row, drawn, usual, reached_at, since
                in zip(rows[span], seen[span], mean[span], grown[span], dried[span], strict=True)]

    return [b for found in spread(part, 64) for b in found]


def front(entries: list[dict], x: np.ndarray, y: np.ndarray, rng: np.random.Generator | None = None, before: int = 20) -> np.ndarray:
    """When the city reached each place, NaN outside the last outline. Between two outlines it spreads outward from the first,
    so that a place halfway between them is reached halfway between their years. `rng` frays the edge."""
    out = np.full(len(x), np.nan)
    last, earlier = None, shapely.Polygon()
    for year, shape in reached(entries):
        inside = np.isnan(out) & shapely.contains_xy(shape, x, y)
        if last is None:
            share = rng.random(int(inside.sum())) if rng is not None else np.full(int(inside.sum()), 0.5)
            last = year - before
        else:
            at = shapely.points(x[inside], y[inside])
            away, ahead = shapely.distance(earlier, at), shapely.distance(shape.boundary, at)
            share = away / (away + ahead + 1)
            if rng is not None:
                share = np.clip(share + rng.normal(0, 0.12, len(share)), 0, 1)
        out[inside] = last + (year - last) * share
        last, earlier = year, shape
    return out


def _building(row: today.Outline, drawn: int, usual: float, reached_at: float, since: int, old) -> Building:
    own, in_old = dice(row.name), old.contains(row.middle)
    if known := started(row.tags, own):
        year = known
    elif in_old:
        year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(1680, 1875))
    else:
        year = drawn if np.isnan(reached_at) else int(reached_at)
        # Many houses of the first years of a quarter made way for higher ones.
        if year < 1950 and own.random() < 0.45:
            year = max(drawn, int(own.integers(1952, 2005)))
    # Few buildings were higher than this before 1950, and those few are landmarks.
    if year < 1950 and looks(row, 2000, usual, rng=dice(row.name + "high"))[1] > 26:
        year = max(drawn, int(own.integers(1955, 2012)))
    year = min(max(year, since + 5 + int(own.integers(0, 15))), place.NOW)
    kind, height = looks(row, year, usual, rng=own)
    return Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))


def looks(row: today.Outline, year: int, usual: float, *, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.8, 1.4) / 3), 1, 14)) * 3 + 0.6
    if area < 80:
        height = min(height, 10)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 22)
    if use in HALLS or (area > 2200 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 14))
    if year < 1950:
        # What is higher today came later, but few of its years are known.
        height = min(height, round(rng.uniform(2, 5.5)) * 3.6)
    if levels and levels < 80:
        height = levels * 3.1 + 0.8
    if tagged and 2 < tagged < 320:
        height = tagged
    if year < 1880:
        kind, height = "tezontle", min(height, 14)
    elif year < 1945:
        kind = "villa" if use in HOUSES or height < 8 else "khedival"
    elif height > TOWER and year > 1965:
        kind = "glass" if rng.random() < 0.4 else "slab"
    elif height > 16:
        kind = "flats" if rng.random() < 0.6 else "slab"
    else:
        # Houses that their owners built and raised floor by floor, painted or left bare.
        kind = "painted" if rng.random() < 0.6 else "dusty"
    return kind, height


def fields(valley: BaseGeometry, water: BaseGeometry, houses: list[Building]) -> list[shapely.Polygon]:
    """The land of the valley that no house of today has reached."""
    from affine import Affine
    from rasterio.features import shapes
    from scipy import ndimage

    step = 25.0
    cells = int(2 * place.HALF / step)
    grid = np.zeros((cells, cells), np.uint8)
    at = np.array([b.shape.centroid.coords[0] for b in houses if b.end == place.NOW])
    column, row = ((v / step).astype(int).clip(0, cells - 1) for v in (at[:, 0] + place.HALF, place.HALF - at[:, 1]))
    grid[row, column] = 1
    # A single farm leaves the fields around it as they are.
    crowd = ndimage.uniform_filter(grid.astype(float), 7) * 49
    free = (ndimage.gaussian_filter((crowd < 4).astype(float), 1.5) > 0.5).astype(np.uint8)
    found = [shapely.geometry.shape(s) for s, value in shapes(free, transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF)) if value == 1]
    open_ = shapely.union_all([s.simplify(step) for s in found if s.area > 40_000])
    return place.polygons(open_.buffer(0).intersection(valley).difference(water))
