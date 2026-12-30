"""The houses of Riga before today's, and of the settlements and villages before and around it.

The walled town keeps its medieval lanes, and the suburbs grew along the roads that are today's streets. So the houses
before today's stand along today's streets, from the year the town reached a place (`growth` in
content/riga/geography.yaml) until today's building takes their ground. That is an assumption, and so are the houses'
sizes and years. Where and from when houses were of brick is drawn by hand (`stone`); elsewhere they are of timber, as the
law required in the suburbs. Fires end some of them, and the open ground before the ramparts all of them (`glacis`).
"""

from __future__ import annotations

import numpy as np
import shapely
import shapely.affinity
from scipy.special import ndtr
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.st_petersburg.fabric import on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import _patches
from atlas.derivations.vilnius.fabric import OLD, SUBURBS, TOWN, Ragged, Rim, blocks
from atlas.importers.osm import Feature

# Metres along the street and behind it: a house in the walled town with its gable to the lane, in the suburbs, and further out.
CROWDED, NEAR, FAR = (8.5, 16.0), (14.0, 10.0), (15.0, 9.0)
# The middle of the walled town.
MIDDLE = [56.9487, 24.1075]
# The share of the street front that was fences, gates and empty lots in the suburbs, before 1800 and after it, and in the walled town.
OPEN, OPEN_TOWN = (0.45, 0.25), 0.05
# Behind the houses on the street, a yard this deep, then storehouses, workshops and stables along its edge, and a garden in the rest.
YARD, BACK = 5.0, (11.0, 7.0)
BACK_FILL = ((TOWN, 0.6), (SUBURBS, 0.18), (np.inf, 0.1))
WOOD_LASTS = (45, 110)
STONE_LASTS = (130, 300)
# Most houses that stood in these years were changed in them: the rebuilding after the siege of 1710, and the tenements of the years before 1914.
TURNS = (1720, 1895)
# Metres across and along a hut of a camp.
HUT = (10.0, 34.0)
# Of the lots from TOWN out to SUBURBS, up to this extra share stayed empty after OLD, as gardens and timber yards.
FARTHER = 0.25


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1201) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from its first years on, until something later needs their ground, and the gardens inside the
    blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=25)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    stone = [(place.year(s["from"]), s["share"], prep(place.area(s["area"]))) for s in geography["stone"]]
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
        start = max(reached, first - 25)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    def stony(at: shapely.Point) -> tuple[int, float]:
        """From when houses here were of brick, and the share of them in the two centuries before."""
        return min(((year, share) for year, share, area in stone if area.contains(at)), default=(1925, 0.0))

    def thin(at: shapely.Point, away: float) -> float:
        return 0.0 if away < TOWN else rim(edge.point(at))

    for block in blocks(features, geography, closed, grown.buffer(260)):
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
                    yards.append((shape, start))
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            start = begins(garden.representative_point(), first)
            if start is not None and garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, start))
    return without_glacis(on_land(out, dry), geography["glacis"]), yards


def without_glacis(houses: list[Building], glacis: dict) -> list[Building]:
    """The houses with every one on the open ground before the ramparts gone from the year it was cleared. None of them
    came back: today's houses there are of the boulevards laid out later."""
    ground, year = prep(place.area(glacis["area"])), place.year(glacis["from"])
    out = []
    for house in houses:
        if ground.contains(house.shape.centroid):
            if house.start >= year - 4:
                continue
            house.end = min(house.end, year)
        out.append(house)
    return out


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
            brick = first >= required or (early < share and first >= required - 200)
            lasts = STONE_LASTS if brick else WOOD_LASTS
            until = last if last - first < lasts[1] or first > 1890 else first + int(rng.integers(*lasts))
            for turn in TURNS:
                if first < turn - 10 < until and rng.random() < (0.5 if not brick else 0.25):
                    until = turn + int(rng.integers(-5, 20))
            late = first > OLD
            open_ = OPEN_TOWN if away < TOWN else OPEN[first > 1800] + late * FARTHER * min((away - TOWN) / (SUBURBS - TOWN), 1.0)
            if throw > open_ + (1 - open_) * thin * late:
                house = _house(shape, first, min(until, last), away, brick, rng, back)
                if back:
                    house.height *= 0.7
                out.append(house)
            first = until
    return out


def timber(start: int, seed: int) -> str:
    """The look of a timber house: logs bare and grey, then boards, plaster and, from the 18th century, paint."""
    if start < 1650:
        return "log"
    if start < 1780:
        return ("log", "wooden", "plastered")[seed % 3]
    return ("pastel", "wooden", "pastel", "plastered")[seed % 4]


def _house(shape: shapely.Polygon, start: int, end: int, away: float, brick: bool, rng: np.random.Generator, back: bool = False) -> Building:
    seed = int(rng.integers(1, 32000))
    if not brick:
        # One storey under a steep roof, or two in the town.
        height = rng.uniform(4.5, 8) if away < SUBURBS else rng.uniform(3.6, 6)
        front = part(shape, rng) if back or away >= TOWN else shape
        return roofed(Building(front, timber(start, seed), height, start, end, seed=seed), 0.95)
    if start < 1700:
        # The merchants' houses of brick, their gables to the lane, with storeys for goods under the roof.
        return roofed(Building(shape, "medieval", rng.uniform(9, 13), start, end, seed=seed), 1.15)
    if start < 1860:
        height = rng.uniform(11, 16) if away < TOWN else rng.uniform(8, 12)
        return roofed(Building(shape, "biedermeier", height, start, end, seed=seed), 0.75)
    # The tenements of the years before the war, of four to six storeys.
    return roofed(Building(shape, "gruenderzeit", rng.uniform(16, 22), start, end, seed=seed), 0.3)


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 1158) -> list[Building]:
    """The two settlements on the Rīdzene before the bishop's town, laid out by rule."""
    found = []
    for entry in geography["early"]:
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        found.append(Quarter(entry["name"], place.area(entry["area"]), years, np.array([s for _, s in entry["levels"]], float), 380))
    return on_land(laid_out(found, closed, [], _early, turns=(1100, 1160), rng=np.random.default_rng(seed), lot=380, block=2200, lasts=(25, 70)), dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Log houses and huts on posts, low, under thatch or boards.
    kind = "log" if rng.random() < 0.6 else "hut"
    return roofed(Building(part(shape, rng), kind, rng.uniform(2.6, 4.2), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.9)


def camps(geography: dict, seed: int = 1941) -> list[Building]:
    """The huts of the camps of the German occupation, in rows. How many there were and how they stood is an estimate."""
    rng = np.random.default_rng(seed)
    out = []
    for camp in geography["camps"]:
        x, y = place.spot(camp["at"])
        rows_, columns = camp["huts"]
        first, last = place.year(camp["from"]), place.year(camp["to"])
        for row in range(rows_):
            for column in range(columns):
                east, north = (column - (columns - 1) / 2) * HUT[0] * 2.4, (row - (rows_ - 1) / 2) * HUT[1] * 1.4
                hut = shapely.box(east - HUT[0] / 2, north - HUT[1] / 2, east + HUT[0] / 2, north + HUT[1] / 2)
                shape = shapely.affinity.translate(shapely.affinity.rotate(hut, -camp["turn"], origin=(0, 0)), x, y)
                out.append(roofed(Building(shape, "wooden", 3.2, first, last, seed=int(rng.integers(1, 32000))), 0.5))
    return out
