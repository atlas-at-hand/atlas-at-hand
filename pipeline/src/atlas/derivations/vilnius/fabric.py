"""The houses of Vilnius before today's, and of the settlements and villages before and around it.

The Old Town keeps the crooked streets that grew below the castles before the charter of 1387, and the suburbs grew
along the roads that are today's streets. So the houses before today's stand along today's streets, from the year the
town reached a place (`growth` in content/vilnius/geography.yaml) until today's building takes their ground. That is an assumption, and so are the houses' sizes and years. Where and from when houses
were of brick and stone is drawn by hand (`stone`); elsewhere they are of timber. Fires end some of them. A house waits
until its ground is dry. The settlements before the town and the villages are laid out by rule (city/quarters.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt
from scipy.special import ndtr
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import STREETS, lanes
from atlas.derivations.st_petersburg.fabric import SMALLEST, on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import Smooth, _patches
from atlas.importers.osm import Feature

# Metres along the street and behind it: a house in the walled town, in the suburbs near it, and further out.
CROWDED, NEAR, FAR = (10.0, 16.0), (13.0, 11.0), (16.0, 9.0)
# Within these distances of the middle of the walled town, by Didžioji street.
TOWN, SUBURBS = 750, 2600
MIDDLE = [54.6810, 25.2875]
# The share of the street front that was fences, gates and empty lots in the suburbs, before 1800 and after it, and in
# the walled town.
OPEN, OPEN_TOWN = (0.4, 0.2), 0.08
# Behind the houses on the street, a yard this deep, then wings, workshops and sheds along its edge, and a garden in the rest.
YARD, BACK = 6.0, (11.0, 7.0)
BACK_FILL = ((TOWN, 0.6), (SUBURBS, 0.15), (np.inf, 0.1))
WOOD_LASTS = (40, 100)
STONE_LASTS = (120, 280)
# Most houses that stood in these years were changed in them: the rebuilding in brick after the fire of 1610, the
# rebuilding after the fires of 1737 and 1748, and the tenements of the 1880s to 1910s.
TURNS = (1610, 1749, 1890)
# Outside the walled town of 1520, which keeps its own outline, a place is tested against the hand-drawn outlines at a
# point moved smoothly by about REACH metres: the first near the town, the second from SUBURBS out. The moves change
# over about REACH_WAVE metres, so the suburbs reach out along some streets and stop short on others.
# The narrow suburbs of the outlines up to OLD keep the first move everywhere.
REACH, REACH_WAVE, WALLED, OLD = (70.0, 260.0), 700.0, 1520, 1840
# Within RIM metres of the edge of the moved town at its largest, ever fewer houses after OLD were built, and none at
# the edge. From TOWN out to SUBURBS, up to this extra share of their lots stayed empty, as gardens and fields.
RIM, FARTHER = 700.0, 0.3


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1323) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from the letters of Gediminas on, until something later needs their ground, and the gardens inside
    the blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=20)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    stone = [(place.year(s["from"]), s.get("share", 1.0), prep(place.area(s["area"]))) for s in geography["stone"]]
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    middle_ = place.spot(MIDDLE)
    grown = shapely.union_all([place.area(a) for entry in geography["growth"] for a in entry["areas"]])
    edge = Ragged(middle_)
    rim = Rim(shapely.union_all([grown, closed.buffer(40)]))
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int) -> int | None:
        reached = edge.reached(growth, at)
        if reached is None:
            return None
        start = max(reached, first - 20)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    def stony(at: shapely.Point) -> tuple[int, float]:
        """From when houses here were of brick or stone, and the share of them in the two centuries before."""
        return min(((year, share) for year, share, area in stone if area.contains(at)), default=(1920, 0.0))

    def thin(at: shapely.Point, away: float) -> float:
        return 0.0 if away < TOWN else rim(edge.point(at))

    for block in blocks(features, geography, closed, grown.buffer(REACH[1])):
        middle = block.representative_point()
        first = edge.reached(growth, middle) or last
        away = float(np.hypot(middle.x - middle_[0], middle.y - middle_[1]))
        size = CROWDED if away < TOWN else NEAR if away < SUBURBS else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            start = begins(at, first)
            if start is not None and not parks.contains(at):
                out += _lot(shape, at, start, fires, stony(at), away, thin(at, away), rng)
        fill = next(share for reach, share in BACK_FILL if away < reach)
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                start = begins(at, first)
                if start is None or parks.contains(at):
                    continue
                if rng.random() < fill:
                    out += _lot(shape, at, start + int(rng.integers(5, 40)), fires, stony(at), away, thin(at, away), rng, back=True)
                    sheds.append(shape)
                elif away < SUBURBS:
                    # An empty piece of the yard has a fruit tree, as long as no later house takes it.
                    yards.append((shape, start))
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            start = begins(garden.representative_point(), first)
            if start is not None and garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, start))
    return on_land(out, dry), yards


def blocks(features: list[Feature], geography: dict, closed: BaseGeometry, grown: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets inside `grown`, without the streets that were cut later
    (st_petersburg/fabric.py), here reaching past the outlines as far as the moved points can."""
    later = {entry["street"] for entry in geography["opened"]}
    strips = []
    for f in features:
        half = STREETS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("name") in later or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        line = place.plane(f.shape)
        if line.length > 6:
            strips.append(line.buffer(half, quad_segs=2))
    found = [p for p in place.polygons(grown.difference(shapely.union_all([closed, *strips]))) if p.area > SMALLEST]
    return [q for p in found for q in lanes(p, apart=90 if np.hypot(*p.representative_point().coords[0]) < SUBURBS else 110) if q.area > SMALLEST]


class Ragged:
    """Places moved smoothly by about REACH metres, more the further out they lie, so that the hand-drawn outlines of
    the growing town come out ragged where they are tested at the moved places."""

    def __init__(self, middle: tuple[float, float], seed: int = 1387):
        self.dx, self.dy = Smooth(REACH_WAVE, seed), Smooth(REACH_WAVE, seed + 1)
        self.middle = middle

    def point(self, at: shapely.Point, far: bool = True) -> shapely.Point:
        away = np.hypot(at.x - self.middle[0], at.y - self.middle[1])
        reach = float(np.interp(away, (TOWN, SUBURBS), REACH)) if far else REACH[0]
        return shapely.Point(at.x + reach * float(self.dx(at.x, at.y)), at.y + reach * float(self.dy(at.x, at.y)))

    def reached(self, growth: Growth, at: shapely.Point) -> int | None:
        """When the town reached the moved place, or None if it never did. The walled town keeps its own outline, and
        the suburbs up to OLD the first move."""
        own = growth.year(at)
        if own is not None and own <= WALLED:
            return own
        near = growth.year(self.point(at, far=False))
        return near if near is not None and near <= OLD else growth.year(self.point(at))


class Rim:
    """How near a place lies to the edge of `town`, from 1 at the edge to 0 at RIM metres in, falling slowly at first,
    read from a grid of 20 m."""

    STEP = 20.0

    def __init__(self, town: BaseGeometry):
        n = int(2 * place.HALF / self.STEP) + 1
        centres = -place.HALF + np.arange(n) * self.STEP
        x, y = np.meshgrid(centres, centres)
        shapely.prepare(town)
        depth = distance_transform_edt(shapely.contains_xy(town, x, y)) * self.STEP
        self.values = np.clip(1 - depth / RIM, 0, 1) ** 0.7

    def __call__(self, at: shapely.Point) -> float:
        n = self.values.shape[0]
        column = int(np.clip(round((at.x + place.HALF) / self.STEP), 0, n - 1))
        row = int(np.clip(round((at.y + place.HALF) / self.STEP), 0, n - 1))
        return float(self.values[row, column])


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, stone: tuple[int, float], away: float,
         thin: float, rng: np.random.Generator, back: bool = False) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them. One at
    the `back` of a yard is lower. Near the town's edge, by `thin`, more of the houses after OLD stay unbuilt."""
    out = []
    throw, early = rng.random(), rng.random()
    if away >= TOWN:
        # Some streets of the suburbs were built up all along, others had more fences and gardens than houses.
        throw = 0.35 * throw + 0.65 * float(ndtr(_patches()(at.x, at.y)))
    required, share = stone
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            stony = first >= required or (early < share and first >= required - 200)
            lasts = STONE_LASTS if stony else WOOD_LASTS
            until = last if last - first < lasts[1] or first > 1890 else first + int(rng.integers(*lasts))
            for turn in TURNS:
                if first < turn - 10 < until and rng.random() < (0.6 if not stony else 0.3):
                    until = turn + int(rng.integers(-5, 30))
            late = first > OLD
            open_ = OPEN_TOWN if away < TOWN else OPEN[first > 1800] + late * FARTHER * min((away - TOWN) / (SUBURBS - TOWN), 1.0)
            if throw > open_ + (1 - open_) * thin * late:
                house = _house(shape, first, min(until, last), away, stony, rng, back)
                if back:
                    house.height *= 0.7
                out.append(house)
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, stone: bool, rng: np.random.Generator, back: bool = False) -> Building:
    seed = int(rng.integers(1, 32000))
    if not stone:
        # Timber houses of one storey, or two in the towns, under steep roofs of shingles; whitewashed from the 17th
        # century in the suburbs.
        height = rng.uniform(4.5, 8) if away < SUBURBS else rng.uniform(3.6, 6)
        kind = "log" if start < 1600 or rng.random() < 0.4 else "plastered"
        front = part(shape, rng) if back or away >= TOWN else shape
        return roofed(Building(front, kind, height, start, end, seed=seed), 0.9)
    if start < 1550:
        # Gothic houses of brick and limestone, of two or three storeys, gable to the street.
        return roofed(Building(shape, "medieval", rng.uniform(9, 13), start, end, seed=seed), 1.0)
    if start < 1800:
        # Houses raised a storey in the Renaissance and the Baroque, behind attics, then plastered.
        height = rng.uniform(11, 16) if away < TOWN else rng.uniform(8, 12)
        return roofed(Building(shape, "biedermeier" if start > 1650 else "medieval", height, start, end, seed=seed), 0.6)
    if start < 1870:
        height = rng.uniform(11, 16) if away < TOWN else rng.uniform(8, 12)
        return roofed(Building(shape, "biedermeier", height, start, end, seed=seed), 0.5)
    # The tenements of the 1870s to 1910s, of four or five storeys.
    return roofed(Building(shape, "gruenderzeit", rng.uniform(15, 21), start, end, seed=seed), 0.3)


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 1000) -> list[Building]:
    """The settlements before the town: the camps at the meeting of the rivers, the hill fort, the homesteads at the
    foot of the hill, the Crooked Castle and the first market, laid out by rule."""
    ground = shapely.union_all([streets(geography, until=1300), closed])
    found = []
    for entry in geography["early"]:
        shape = place.area(entry["area"]) if "area" in entry else shapely.Point(place.spot(entry["at"])).buffer(entry["radius"], 12)
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        found.append(Quarter(entry["name"], shape, years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", 420)))
    houses = laid_out(found, ground, [], _early, turns=(-1000, 1000, 1390), rng=np.random.default_rng(seed),
                      lot=420, block=2600, lasts=(30, 90))
    return on_land(houses, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 1000:
        # Houses sunk into the ground and huts of posts, with a low roof of thatch or boards.
        return roofed(Building(part(shape, rng), "hut", rng.uniform(2.4, 3.6), start, end, seed=seed, paved=False), 0.9)
    if start < 1230 or rng.random() < 0.6:
        return roofed(Building(part(shape, rng), "log", rng.uniform(3.4, 5.5), start, end, seed=seed, paved=False), 1.0)
    # The first houses of brick in the market settlement below the castles.
    return roofed(Building(part(shape, rng), "medieval", rng.uniform(5, 8), start, end, seed=seed), 1.0)
