"""Today's buildings of Kyoto, with the years they were built.

Inside the city of Kyoto the outlines and heights come from PLATEAU, which measured every building from the air and
says whether it is of wood or of concrete and steel. Outside the city, in Uji, Mukō, Ōtsu and the towns to the south,
they come from OpenStreetMap, whose outlines in Japan were mostly traced from the maps of the Geospatial Information
Authority, with the mean height of their hectare as satellites saw it. Neither has years. The halls of temples, shrines
and palaces take the years of their precincts. In the old city a low house of wood is a machiya of any time since the
Edo period. Elsewhere hand-drawn outlines of the growing city give the year before 1975, and satellites after it.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.special import ndtr

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import HALLS, dice, number, started
from atlas.derivations.kyoto import noise
from atlas.derivations.kyoto.fabric import PATCH, WAVE, WAVY
from atlas.fetch import raw_path
from atlas.importers import plateau_kyoto
from atlas.importers.osm import Feature

SOURCE_ID = plateau_kyoto.SOURCE_ID
SMALLEST = 20
# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the
# files small. Far out they are mostly sheds and the small houses of the suburbs, seen only from high up.
FAR = ((4000, 45), (6500, 80), (9000, 120))
# Low houses of wood in the old city: the share that stands since before the war, and the years of the others.
KEPT = 0.35
OLD_HOUSE = (1865, 1915, 1945)
REBUILT = (1950, 1980, 2020)
# Lower than this to the ridge, and not larger than this, a house of wood in the old city is a machiya.
LOW, SMALL = 10.5, 260
# OpenStreetMap's buildings within this distance of one of PLATEAU's are the same building.
SAME = 2.0


def outlines(data_dir: Path, features: list[Feature], taken: set[str], part: int = 0, parts: int = 1) -> list[tuple[today.Outline, bool | None, float | None]]:
    """Every building of today but the landmarks', with whether it is solid and its measured height, where known.

    With `parts`, only every so many buildings from the one numbered `part`, so that several processes can share the work.
    """
    path = raw_path(data_dir, city.lock(SOURCE_ID).get(plateau_kyoto.FILE).sha256)
    west, south = place.to_globe(-place.HALF, -place.HALF)
    east, north = place.to_globe(place.HALF, place.HALF)
    every = [h for h in plateau_kyoto.read(path, (west, south, east, north)) if not h.open]
    houses = every[part::parts]
    shapes = place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms
    out = []
    for house, shape in zip(houses, shapes, strict=True):
        for index, piece in enumerate(place.polygons(shapely.make_valid(shape))):
            outline = _kept(piece)
            if outline is not None:
                out.append((today.Outline(f"{house.id}.{index}", {"building": "yes"}, outline, outline.centroid), house.solid, house.height))
    # Only OpenStreetMap's buildings away from PLATEAU's are needed, and finding them first in degrees saves planing the rest.
    tree = shapely.STRtree([h.shape for h in every])
    candidates = [f for f in features if "building" in f.tags and f.shape.geom_type.endswith("Polygon")][part::parts]
    near, _ = tree.query([f.shape for f in candidates], predicate="dwithin", distance=SAME / 111_000)
    alone = np.ones(len(candidates), bool)
    alone[near] = False
    for row in today.outlines([f for f, keep in zip(candidates, alone.tolist(), strict=True) if keep], taken):
        outline = _kept(row.shape)
        if outline is not None:
            out.append((today.Outline(row.name, row.tags, outline, outline.centroid), None, None))
    return out


def _kept(shape: shapely.Polygon) -> shapely.Polygon | None:
    middle = shape.centroid
    away = np.hypot(middle.x, middle.y)
    if shape.area < max([SMALLEST, *(shed for far, shed in FAR if away > far)]) or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985:
        return None
    return clean(shape, 0.6)


def buildings(rows: list, data_dir: Path, geography: dict, features: list[Feature], seed: int = 1950) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r, _, _ in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r, _, _ in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=40)
    old = place.area(geography["later"][0]["areas"][0])
    halls = [[place.area(h["area"]) if "area" in h else None, place.year(h["year"]), h["style"], h.get("gone"), h.get("osm")] for h in geography["halls"]]
    precincts(halls, features)
    return _years(rows, seen, mean, later, old, halls)


def precincts(halls: list, features: list[Feature]) -> None:
    """The outlines of the precincts that the content names by OpenStreetMap's id."""
    shapes = {f.id: f.shape for f in features if f.shape.geom_type.endswith("Polygon")}
    for hall in halls:
        if hall[0] is None:
            if hall[4] not in shapes:
                raise ValueError(f"OpenStreetMap has no precinct {hall[4]}")
            hall[0] = shapely.make_valid(place.plane(shapes[hall[4]]))


def _years(rows, seen, mean, later, old, halls) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r, _, _ in rows]).T
    # The first precinct that holds each building, if any.
    found, which = shapely.STRtree([h[0] for h in halls]).query(shapely.points(x, y), predicate="within")
    first = np.full(len(rows), -1)
    for i, h in zip(found[::-1].tolist(), which[::-1].tolist(), strict=True):
        first[i] = h if first[i] < 0 else min(first[i], h)
    # The hand-drawn outlines are straight, and the city's edge was not: a building is judged by a point moved a little.
    wx, wy = noise.warped(x, y, WAVY, WAVE, seed=1868)
    olds = shapely.contains_xy(old, wx, wy)
    soon = noise.field(x, y, PATCH, seed=1869)
    out = []
    for (row, solid, measured), drawn, usual, h, in_old, px, py, early in zip(rows, seen.tolist(), mean.tolist(), first.tolist(), olds.tolist(),
                                                                          wx.tolist(), wy.tolist(), soon.tolist(), strict=True):
        own = dice(row.name)
        hall = (halls[h][1], halls[h][2], halls[h][3]) if h >= 0 else None
        if hall and row.shape.area < 30:
            continue
        if hall and not solid:
            year, style, gone = hall
            height = float(np.clip((measured or 9) * 0.62, 3.5, 20))
            first, seed_ = started(row.tags, own) or year, int(own.integers(1, 32000))
            spans = [(first, gone[0]), (max(first, gone[1]), place.NOW)] if gone and first < gone[0] else [(first, place.NOW)]
            # The temples of the hills stand among moss and trees, those of the city on gravel courts between the houses.
            out += [roofed(Building(row.shape, style, height, start, end, seed=seed_, paved=in_old), 0.62) for start, end in spans]
            continue
        kind, height, pitch = looks(row, solid, measured, usual, own)
        if known := started(row.tags, own):
            year = known
        elif in_old and kind == "machiya":
            year = int(own.triangular(*OLD_HOUSE)) if own.random() < KEPT else int(own.triangular(*REBUILT))
        elif in_old:
            year = int(own.triangular(1950, 1990, 2020))
        else:
            year = _grown(later, px, py, early, own) or drawn
        if kind == "machiya" and year >= 1950:
            kind = "jutaku" if year > 1975 else "mokuzo"
        if kind == "mokuzo" and year > 1985:
            kind = "jutaku"
        if kind in ("glass", "slab", "flats") and year < 1975:
            kind = "council"
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, pitch) if pitch else building)
    return out


def _grown(later: Growth, x: float, y: float, early: float, rng: np.random.Generator) -> int | None:
    """When the city reached a place, between the last outline that leaves it out and the first that holds it: sooner
    where the field `early` is low, so that it grew in patches and along its roads rather than evenly."""
    last = later.steps[0][0] - later.before
    at = shapely.Point(x, y)
    for year, shape in later.steps:
        if shape.contains(at):
            return int(last + (year - last) * min(0.999, float(ndtr(0.8 * early + 0.6 * rng.standard_normal()))))
        last = year
    return None


def looks(row: today.Outline, solid: bool | None, measured: float | None, usual: float, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, the height of the eaves and the pitch of the roof, or 0 for a flat one."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    top = measured if measured and 2 < measured < 300 else tagged if tagged and 2 < tagged < 300 else levels * 3.1 + 1 if levels and levels < 80 else None
    if solid is None:
        # OpenStreetMap's buildings outside the city: small and low ones are houses of wood.
        solid = bool((top and top > 11) or area > 600 or use in HALLS or (usual or 0) > 10)
    if top is None:
        top = float(np.clip((usual or 7) * rng.uniform(0.8, 1.3), 4, 40)) if solid else rng.uniform(6, 8.5)
    if not solid:
        if top < LOW and area < SMALL:
            return "machiya", max(3.2, top * 0.68), 0.5
        return "mokuzo", max(3.4, top * 0.72), 0.45
    if use in HALLS or (area > 2500 and top < 20):
        return "hall", top, 0.0
    if top > 45:
        return ("glass" if rng.random() < 0.5 else "slab"), top, 0.0
    if area < 160 and top < 13:
        return "jutaku", top, 0.0
    return "flats", top, 0.0
