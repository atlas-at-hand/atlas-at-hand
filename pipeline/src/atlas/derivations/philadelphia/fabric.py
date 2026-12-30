"""The houses of Philadelphia before today's, of which nobody knows each, so they are estimates.

Penn's grid of 1682 still carries the city's streets, and so do the later grids around it. The houses before today's stand
along the edges of today's blocks, from the year the town reached a place (`growth` in content/philadelphia/geography.yaml).
Penn drew his city from river to river, but it filled from the Delaware side, and slowly, so lots near the edge waited
years for a house. Philadelphia built in rows: a few houses under one roof along the street, with wings and small houses in
the yards behind them in the old town. Each stands until a building of today takes its ground, or a clearance does. Works and mills with large halls stood
in the quarters of `works`. Where the fire of 1985 took a block, its houses end then (`burned`). The Lenape towns and
the villages of the country are laid out by rule (city/quarters.py).
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import halves
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.london import fabric as london
from atlas.derivations.los_angeles.fabric import SMALLEST, STREETS
from atlas.derivations.mexico_city.work import spread
from atlas.derivations.moscow.fabric import lanes
from atlas.derivations.paris.fabric import until
from atlas.derivations.washington.fabric import Reach
from atlas.importers.osm import Feature

# Metres along the street and behind it of a few row houses under one roof: in the old town, and farther out.
NEAR, FAR = (13.0, 9.5), (24.0, 11.0)
# How far from the middle the old town's small pieces end, in metres.
MIDDLE = 3200
# Small houses and wings in the yards of the blocks that the town reached by this year: square metres of a lot, and the share built on.
YARDS = (1850, 95.0, 0.5)
# Years on average, after the town reached a place, before a block began to fill and before a lot in it was built on.
BLOCK, FILL, LATEST = 5.0, 14.0, 1935
# Along the roads out of town: the years a lot waited on average, and the share of lots built on at all.
ROADSIDE = (25.0, 0.6)
# An old house that a building of today replaced within so many years was hardly there.
SHORT = 25
# How many metres the outlines' edges are warped. The grid's streets kept the town's edge straighter than Washington's.
WARP = 90.0
# Works and mills: metres along the street and behind it, and metres high.
WORKS, STOREYS = (46.0, 17.0), (12.0, 21.0)
# The parts that the cutting of the blocks into lots is split into, for as many processes as there are.
TASKS = 64
# A house of wood stood about so many years. The city forbade new ones in its dense parts, and brick took over early.
TIMBER = (30, 70)


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, standing: list[Building], seed: int = 1682) -> list[Building]:
    """The houses along today's streets before today's, until a building of today or a clearance takes their ground."""
    reach = Reach(geography["growth"], geography["ribbons"], WARP)
    land = shapely.union_all([*(place.area(a) for a in reach.with_roads(geography)["growth"][-1]["areas"]), reach.steps[-1][1]])
    lost = shapely.union_all([place.area(a) for a in geography["lost"]["areas"]])
    parks = prep(green.difference(lost))
    kept = [(place.year(k["from"]), place.year(k["to"]), prep(place.area(k["area"]))) for k in geography["kept"]]
    cleared = [(place.year(c["year"]), prep(place.area(c["area"]))) for c in geography["cleared"]]
    works = [(place.year(w["from"]), place.year(w["to"]), w.get("share", 0.6), prep(place.area(w["area"]))) for w in geography["works"]]
    found = blocks(features, land, closed)
    middles = np.array([b.representative_point().coords[0] for b in found])
    firsts, _ = reach.years(middles)
    spots, places = shapely.points(middles), list(zip(found, firsts.tolist(), strict=True))

    def cut(n: int) -> list[tuple]:
        rng = np.random.default_rng([seed, n])
        out = []
        for i in range(n, len(places), TASKS):
            block, first = places[i]
            own, near = rng.exponential(BLOCK), np.hypot(*middles[i]) < MIDDLE
            mill = next(((start, end) for start, end, share, area in works if area.contains(spots[i]) and rng.random() < share), None)
            shapes = [(s, None) for s in london.rows(block, *(NEAR if near else FAR), rng)]
            if near and first < YARDS[0]:
                shapes += [(s, None) for p in place.polygons(block.buffer(-NEAR[1] - 2.5)) for s in _yards(p, rng)]
            if mill:
                shapes += [(s, mill) for s in london.rows(block, *WORKS, rng)]
            out += [(shape, own, mill, years) for shape, years in shapes if not parks.contains(shape.centroid)]
        return out

    cuts = [lot for part in spread(cut, TASKS) for lot in part]
    lots, owns, mills = [c[0] for c in cuts], [c[1] for c in cuts], [(c[2], c[3]) for c in cuts]
    at = np.array([lot.centroid.coords[0] for lot in lots]).reshape(-1, 2)
    reached, roadside = reach.years(at)

    def stood(i: int, rng: np.random.Generator) -> list[Building]:
        """The houses of a lot, one after another."""
        point, first = shapely.Point(at[i]), reached[i]
        end = min((year for year, area in cleared if area.contains(point)), default=place.NOW)
        for opened, ended, area in kept:
            if area.contains(point) and opened < end:
                end = min(end, opened) if first < opened - 5 else end
                first = max(first, ended) if first >= opened - 5 else first
        works_here, mill = mills[i]
        if mill:
            start = mill[0] + int(rng.integers(0, 30))
            last = min(mill[1] - int(rng.integers(0, 25)), end)
            if last - start <= 10:
                return []
            return [Building(lots[i], "brick" if rng.random() < 0.2 else "rowhouse", rng.uniform(*STOREYS), start, last, seed=int(rng.integers(1, 32000)))]
        if roadside[i] and rng.random() > ROADSIDE[1]:
            return []
        delay = rng.exponential(ROADSIDE[0]) if roadside[i] else owns[i] + rng.exponential(FILL)
        # Works took the ground of the houses that stood there before.
        start, end = int(min(first + delay, LATEST)), min(end, works_here[0] + 15) if works_here else end
        return _lot(lots[i], start, end, float(np.hypot(*at[i])), rng)

    lived = np.flatnonzero(~np.isnan(reached))

    def share(n: int) -> list[Building]:
        rng = np.random.default_rng([seed, TASKS, n])
        return [b for i in lived[n::TASKS] for b in stood(i, rng)]

    out = [b for part in spread(share, TASKS) for b in part]
    return [b for b in until(out, standing, []) if b.end - b.start >= SHORT or b.end - b.start >= 6 and (b.end < place.NOW and b.kind == "wooden")]


def blocks(features: list[Feature], area: BaseGeometry, closed: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets inside `area`, without `closed` land, as Los Angeles's blocks are. The streets' middle
    lines cut the ground into faces first, and each face then loses the strips of its own streets, which is much faster
    than joining all the strips of a city with this many streets."""
    streets = [f for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in STREETS and not f.tags.get("tunnel") and not f.tags.get("bridge")]
    window = area.intersection(shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF))
    lines = [place.plane(f.shape) for f in streets]
    strips = shapely.buffer(lines, [STREETS[f.tags["highway"]] for f in streets], quad_segs=2)
    faces = place.polygons(shapely.polygonize([shapely.union_all([*lines, window.boundary])]))
    faces = [f for f, inside in zip(faces, shapely.contains(window, [f.representative_point() for f in faces]).tolist(), strict=True) if inside and f.area > SMALLEST]
    tree, shut = shapely.STRtree(strips), prep(closed)

    def cut(n: int) -> list[shapely.Polygon]:
        out = []
        for face in faces[n::TASKS]:
            open_ = face.difference(shapely.union_all(strips[tree.query(face)]))
            if shut.intersects(open_):
                open_ = open_.difference(closed)
            # Large blocks of today, such as a campus or a yard, were crossed by lanes that are gone.
            out += [q for p in place.polygons(open_) if p.area > SMALLEST for q in lanes(p, apart=110) if q.area > SMALLEST]
        return out

    return [block for part in spread(cut, TASKS) for block in part]


def _yards(shape: shapely.Polygon, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    for piece in halves(shape, YARDS[1], 2.2, rng):
        if rng.random() < YARDS[2]:
            outline = clean(piece, 0.8)
            if outline is not None and outline.area > 28:
                yield outline


def _lot(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator) -> list[Building]:
    """A house of wood first where the town is young or far out, then brick until it is replaced."""
    out = []
    if start < 1860 and rng.random() < (0.6 if start < 1720 else 0.3 if away < MIDDLE else 0.5):
        lasts = int(rng.integers(*TIMBER))
        out.append(_house(shape, start, min(start + lasts, end), away, rng, "wooden"))
        start += lasts
    if end - start >= 4:
        out.append(_house(shape, start, end, away, rng, "rowhouse"))
    return [b for b in out if b.end > b.start]


def _house(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator, kind: str) -> Building:
    centre = away < 1700
    if kind == "wooden":
        height, pitch = rng.uniform(4.5, 6.5), 0.8
    elif start < 1800:
        height, pitch = rng.uniform(6.5, 9.5) if centre else rng.uniform(5.5, 8), 0.75
    elif start < 1865:
        height, pitch = rng.uniform(8, 12) if centre else rng.uniform(6.5, 9), 0.6
    else:
        # From the 1860s on rows were built under flat roofs.
        height, pitch = rng.uniform(10, 17) if centre else rng.uniform(6.5, 9.5), 0.0
    building = Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000)))
    return roofed(building, pitch) if pitch else building


def burned(houses: list[Building], geography: dict) -> list[Building]:
    """Houses that stood where a fire took a block end in its year."""
    for entry in geography["burned"]:
        area, year = prep(place.area(entry["area"])), place.year(entry["year"])
        for b in houses:
            if b.start < year < b.end and area.contains(b.shape.centroid):
                b.end = year
    return houses


def villages(geography: dict, closed: BaseGeometry, seed: int = 1633) -> list[Building]:
    """The towns of the Lenape, the farms of the Swedes and the villages around the city, laid out by rule."""
    found = []
    for entry in geography["villages"]:
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        shares = np.array([share for _, share in entry["levels"]], float)
        found.append(Quarter(entry["name"], shapely.Point(place.spot(entry["at"])).buffer(entry["radius"], 16), years, shares, entry.get("lot", 800)))
    kinds = {entry["name"]: entry.get("kind", "village") for entry in geography["villages"]}
    return laid_out(found, closed, [], lambda q, shape, start, end, rng: _village(kinds[q.name], shape, start, end, rng),
                    turns=(), rng=np.random.default_rng(seed), lot=800, lasts=(20, 45))


def _village(kind: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    x, y = shape.centroid.coords[0]
    seed = int(rng.integers(1, 32000))
    if kind == "native":
        # A house of bent saplings under bark, round or somewhat longer than wide.
        house = place.rectangle(x, y, rng.uniform(4, 6), rng.uniform(5, 13), rng.uniform(0, 180))
        return roofed(Building(shapely.geometry.polygon.orient(house), "hut", rng.uniform(2.4, 3.2), start, end, seed=seed, paved=False), 1.2)
    house = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(5.5, 7.5), rng.uniform(7.5, 12), rng.uniform(0, 180)))
    if kind == "log":
        return roofed(Building(house, "log", rng.uniform(2.6, 3.6), start, end, seed=seed, paved=False), 0.9)
    return roofed(Building(house, "wooden" if rng.random() < 0.5 else "rowhouse", rng.uniform(4.5, 7), start, end, seed=seed, paved=False), 0.8)
