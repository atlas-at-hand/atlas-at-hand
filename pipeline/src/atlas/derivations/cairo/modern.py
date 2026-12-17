"""Today's buildings of Cairo, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures. Hardly any has a year or a height. In the old quarters and the towns of before 1950 hand-drawn outlines give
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
from atlas.derivations.city.lots import Growth, box_around, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-cairo-2026"
# Smaller outlines are sheds, stairs and scraps of larger ones. Larger ones without a name are whole rows of houses.
SMALLEST, LARGEST, ROW = 44, 800, 300
# In the old quarters most houses of today came after the first of these years and before the last.
REBUILT = (1885, 1958, 2004)
# One old house in so many still stands.
KEPT = 0.05
# Higher than this only with steel and lifts.
TOWER = 42


def outlines(data_dir: Path, features: list[Feature], taken: set[str], source_id: str = SOURCE_ID) -> list[today.Outline]:
    """Every building of today but the landmarks', on the city's plane, from the Overture extract of `source_id`."""
    path = raw_path(data_dir, city.lock(source_id).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground]
    ids = [(h.record or "").split("@")[0] if h.dataset == "OpenStreetMap" else "" for h in houses]
    shapes = place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms
    out = []
    for house, osm, shape in zip(houses, ids, shapes, strict=True):
        own = tags.get(osm, {})
        if osm in taken or own.get("building") in today.LEAVE:
            continue
        own = {**own, "building": own.get("building", "yes")}
        if house.height:
            own.setdefault("height", str(house.height))
        if house.floors:
            own.setdefault("building:levels", str(house.floors))
        for part, piece in enumerate(place.polygons(shape)):
            middle = piece.centroid
            if piece.area < SMALLEST or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985:
                continue
            for at, lot in enumerate(_lots(piece, named=bool(own.get("name")), name=f"{house.id}.{part}")):
                out.append(today.Outline(f"{osm or house.id}.{part}.{at}", own, lot, lot.centroid))
    return out


def _lots(shape: shapely.Polygon, *, named: bool, name: str) -> list[shapely.Polygon]:
    """The outline with few corners, or several houses where it is as large as a row of them."""
    if shape.area > LARGEST and not named:
        box = box_around(shape)
        deep = min(np.hypot(*(box[1] - box[0])), np.hypot(*(box[2] - box[1])))
        # A wide one is a hall.
        if deep < 46:
            return [lot for piece in halves(shape, ROW, 0.0, dice(name)) if (lot := clean(piece, 1.0)) is not None and lot.area > SMALLEST]
    outline = clean(shape, 1.0)
    if outline is None:
        return []
    if shape.area < 700 and len(outline.exterior.coords) > 5:
        box = shapely.Polygon(box_around(outline))
        if outline.area > 0.82 * box.area:
            # As large as the outline itself.
            part = (outline.area / box.area) ** 0.5
            outline = shapely.geometry.polygon.orient(shapely.affinity.scale(box, part, part))
    return [outline]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1870) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=20)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    brick = prep(shapely.union_all([place.area(points) for points in geography["brick"]]))
    tombs = prep(shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] == "tombs"]))
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(1750, 1875))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for higher ones.
            if year < 1950 and own.random() < 0.45:
                year = max(drawn, int(own.integers(1952, 2005)))
        kind, height = looks(row, year, usual, brick=brick.contains(row.middle), tomb=tombs.contains(row.middle), rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, *, brick: bool, tomb: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 9) * rng.uniform(0.8, 1.45) / 3), 1, 14)) * 3 + 0.6
    if area < 80:
        height = min(height, 13)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 22)
    if tomb:
        return "bayed" if rng.random() < 0.4 else "mudbrick", min(height, rng.uniform(3.4, 7.5))
    if use in HALLS or (area > 2200 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 14))
    if year < 1950:
        # What is higher today came later, but few of its years are known.
        height = min(height, round(rng.uniform(2.5, 6.4)) * 3.4)
    if levels and levels < 80:
        height = levels * 3.1 + 0.8
    if tagged and 2 < tagged < 290:
        height = tagged
    if year < 1876:
        kind, height = "bayed", min(height, 13)
    elif use in HOUSES or (year < 1955 and height < 10):
        kind = "villa" if rng.random() < 0.5 else "khedival"
    elif year < 1945:
        kind = "khedival"
    elif height > TOWER and year > 1970:
        kind = "glass" if rng.random() < 0.3 else "slab"
    else:
        kind = "redbrick" if rng.random() < (0.72 if brick and year > 1962 else 0.1) else "dusty"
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
