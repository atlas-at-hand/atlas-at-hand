"""Today's buildings of Baghdad, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from
satellite pictures. The programs cut many a house into several pieces, so pieces closer than a metre are joined, and
rows of houses that share walls are cut into lots again. Hardly any has a year or a height. In the old towns and the
quarters of before 1958 hand-drawn outlines give the year, and elsewhere satellites (city/built.py). Heights are the
mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import Growth, box_around, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.derivations.common import SHARED, worker_count
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-baghdad-2026"
# Pieces closer than this many metres are one house. Smaller ones are sheds, tanks and stairs on roofs.
JOINED, SMALLEST = 1.0, 40
# Larger ones without a name are rows of houses, and are cut into lots of about this size.
LARGEST, ROW = 700, 220
# Farther from the middle, in metres, the smallest pieces are left out and rows are cut into fewer lots, to keep the files small.
FAR = 5_000
# In the old towns most houses of today came after the first of these years and before the last.
REBUILT = (1890, 1965, 2010)
# One old house in so many still stands.
KEPT = 0.06
# Higher than this only with steel and lifts.
TOWER = 40


def outlines(data_dir: Path, features: list[Feature], taken: set[str], source_id: str = SOURCE_ID, smallest: tuple[int, int] = (SMALLEST, 2 * SMALLEST)) -> list[today.Outline]:
    """Every building of today but the landmarks', on the city's plane, from the Overture extract of `source_id`, with the pieces of one house joined.

    Pieces under the first of the `smallest` square metres are left out, and beyond FAR those under the second.
    """
    path = raw_path(data_dir, city.lock(source_id).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground]
    ids = [(h.record or "").split("@")[0] if h.dataset == "OpenStreetMap" else "" for h in houses]
    shapes = np.array(place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms)
    middles = shapely.centroid(shapes)
    inside = (np.abs(shapely.get_x(middles)) < place.HALF * 0.985) & (np.abs(shapely.get_y(middles)) < place.HALF * 0.985)
    keep = [i for i in np.flatnonzero(inside) if ids[i] not in taken and tags.get(ids[i], {}).get("building") not in today.LEAVE]
    # Named buildings, mosques and those with heights stay as they are.
    alone = np.array([bool(tags.get(ids[i], {}).get("name") or tags.get(ids[i], {}).get("building") == "mosque" or houses[i].height or houses[i].floors) for i in keep])
    parts = shapes[keep]
    named = np.array([bool(tags.get(ids[i], {}).get("name")) for i in keep])
    jobs = _groups(parts, alone)
    SHARED.update(parts=parts, named=named, here=place.here(), smallest=smallest)
    try:
        with ProcessPoolExecutor(worker_count(), mp_context=multiprocessing.get_context("fork")) as pool:
            done = list(pool.map(_outlines, jobs, chunksize=4))
    finally:
        SHARED.clear()
    out = []
    for found in done:
        for first, name, lots in found:
            house, osm = houses[keep[first]], ids[keep[first]]
            own = {**tags.get(osm, {})}
            own["building"] = own.get("building", "yes")
            if house.height:
                own.setdefault("height", str(house.height))
            if house.floors:
                own.setdefault("building:levels", str(house.floors))
            for at, lot in enumerate(shapely.from_wkb(lots)):
                out.append(today.Outline(f"{osm or house.id}.{name}.{at}", own, lot, lot.centroid))
    return out


def _groups(parts: np.ndarray, alone: np.ndarray, cell: float = 500.0) -> list[tuple[np.ndarray, np.ndarray]]:
    """Pieces closer than JOINED to each other, in batches by the square of the map where each group begins.

    Each batch holds the numbers of its pieces and the group of each.
    """
    tree = shapely.STRtree(parts)
    a, b = tree.query(parts, predicate="dwithin", distance=JOINED)
    joined = ~alone[a] & ~alone[b]
    _, group = connected_components(coo_matrix((np.ones(joined.sum()), (a[joined], b[joined])), shape=(len(parts), len(parts))), directed=False)
    middles = shapely.centroid(parts)
    first = np.full(group.max() + 1, len(parts))
    np.minimum.at(first, group, np.arange(len(parts)))
    squares = np.floor(np.column_stack([shapely.get_x(middles), shapely.get_y(middles)])[first[group]] / cell).astype(int)
    order = np.lexsort(squares.T)
    edges = np.flatnonzero(np.any(np.diff(squares[order], axis=0) != 0, axis=1)) + 1
    return [(chunk, group[chunk]) for chunk in np.split(order, edges)]


def _outlines(job: tuple[np.ndarray, np.ndarray]) -> list[tuple[int, str, list[bytes]]]:
    """The houses of one batch: for each, the number of its largest piece, a name, and its lots."""
    chunk, groups = job
    parts, named = SHARED["parts"][chunk], SHARED["named"][chunk]
    out = []
    with place.visit(SHARED["here"]):
        area = shapely.area(parts)
        for g in np.unique(groups):
            members = np.flatnonzero(groups == g)
            best = members[np.argmax(area[members])]
            if len(members) == 1:
                shape = parts[best]
            else:
                grown = shapely.buffer(parts[members], JOINED / 2 + 0.05, join_style="mitre", quad_segs=1)
                shape = shapely.union_all(grown).buffer(-JOINED / 2 - 0.05, join_style="mitre")
            far = float(np.hypot(*parts[best].centroid.coords[0])) > FAR
            for part, piece in enumerate(place.polygons(shape)):
                if piece.area < SHARED["smallest"][1 if far else 0]:
                    continue
                lots = _lots(piece, named=bool(named[best]), name=f"{chunk[best]}.{part}", row=ROW * (2.2 if far else 1))
                out.append((int(chunk[best]), f"{g}.{part}", [lot.wkb for lot in lots]))
    return out


def _lots(shape: shapely.Polygon, *, named: bool, name: str, row: float = ROW) -> list[shapely.Polygon]:
    """The outline with few corners, or several houses where it is as large as a row of them."""
    if shape.area > LARGEST and not named:
        box = box_around(shape)
        deep = min(np.hypot(*(box[1] - box[0])), np.hypot(*(box[2] - box[1])))
        # A wide one is a hall.
        if deep < 40:
            return [lot for piece in halves(shape, row, 0.0, dice(name)) if (lot := clean(piece, 1.0)) is not None and lot.area > SMALLEST]
    outline = clean(shape, 1.0)
    if outline is None:
        return []
    if shape.area < 600 and len(outline.exterior.coords) > 5:
        box = shapely.Polygon(box_around(outline))
        if outline.area > 0.8 * box.area:
            part = (outline.area / box.area) ** 0.5
            outline = shapely.geometry.polygon.orient(shapely.affinity.scale(box, part, part))
    return [outline]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1921) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    poor = prep(shapely.union_all([place.area(points) for points in geography["crowded"]]))
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(1780, 1900))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for larger ones.
            if year < 1960 and own.random() < 0.4:
                year = max(drawn, int(own.integers(1962, 2012)))
        kind, height = looks(row, year, usual, crowded=poor.contains(row.middle), rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, *, crowded: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and walls too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.8, 1.4) / 3.2), 1, 12)) * 3.2 + 0.8
    if area < 90:
        height = min(height, 7.2)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 20)
    if use in HALLS or (area > 2500 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 13))
    if levels and levels < 60:
        height = levels * 3.2 + 0.8
    if tagged and 2 < tagged < 300:
        height = tagged
    if year < 1920:
        return ("bayed" if rng.random() < 0.7 else "mudbrick"), min(height, 10)
    if height > TOWER and year > 1975:
        return ("glass" if rng.random() < 0.35 else "slab"), height
    if crowded and year > 1960:
        # Houses of plastered blocks on small plots, built by their owners.
        return ("dusty" if rng.random() < 0.7 else "baghdadi"), min(height, 10.4)
    if use in HOUSES or height < 11:
        return ("baghdadi" if year < 1990 or rng.random() < 0.55 else "villa"), height
    return ("dusty" if year > 1970 or rng.random() < 0.5 else "khedival"), height
