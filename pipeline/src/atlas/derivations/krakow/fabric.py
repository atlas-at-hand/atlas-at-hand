"""The houses of Kraków before today's, and of the settlements and villages before and around it.

The charter of 1257 laid out the grid of streets that the Old Town still has, Kazimierz kept the streets of its charter
of 1335, and the suburbs grew along the roads that are today's streets. So the houses before today's stand along
today's streets, from the year the town reached a place (`growth` in content/krakow/geography.yaml) until today's
building takes their ground. That is an assumption, and so are the houses' sizes and years. Where and from when houses
were of brick and stone is drawn by hand (`stone`); elsewhere they are of timber. Fires end some of them. A house waits
until its ground is dry. The settlements before the town and the villages are laid out by rule (city/quarters.py).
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
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.st_petersburg.fabric import blocks, on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import Edge, _patches
from atlas.importers.osm import Feature

# Metres along the street and behind it: a house in the walled towns, in the suburbs near them, and further out.
CROWDED, NEAR, FAR = (10.0, 16.0), (13.0, 11.0), (16.0, 9.0)
# Within these distances of St Mary's.
TOWN, SUBURBS = 650, 2600
MIDDLE = [50.0616, 19.9394]
# The share of the street front that was fences, gates and empty lots in the suburbs, before 1800 and after it, and in
# the walled towns.
OPEN, OPEN_TOWN = (0.4, 0.2), 0.08
# Behind the houses on the street, a yard this deep, then wings, workshops and sheds along its edge, and a garden in the rest.
YARD, BACK = 6.0, (11.0, 7.0)
BACK_FILL = ((TOWN, 0.6), (SUBURBS, 0.15), (np.inf, 0.1))
WOOD_LASTS = (40, 100)
STONE_LASTS = (120, 280)
# Most houses that stood in these years were changed in them: the Mongol raid of 1241 and the charter, the Swedish
# siege of 1655 to 1657, and the tenements of the 1880s to 1910s.
TURNS = (1257, 1657, 1890)


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1257) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the towns from the charter on, until something later needs their ground, and the gardens inside
    the blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=20)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    stone = [(place.year(s["from"]), s.get("share", 1.0), prep(place.area(s["area"]))) for s in geography["stone"]]
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    middle_ = place.spot(MIDDLE)
    edge = Edge()
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int) -> int:
        start = max(edge.reached(growth, at) or last, first - 20)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    def stony(at: shapely.Point) -> tuple[int, float]:
        """From when houses here were of brick or stone, and the share of them in the two centuries before."""
        return min(((year, share) for year, share, area in stone if area.contains(at)), default=(1890, 0.0))

    for block in blocks(features, geography, closed):
        middle = block.representative_point()
        first = edge.reached(growth, middle) or last
        away = float(np.hypot(middle.x - middle_[0], middle.y - middle_[1]))
        size = CROWDED if away < TOWN else NEAR if away < SUBURBS else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                out += _lot(shape, at, begins(at, first), fires, stony(at), away, rng)
        fill = next(share for reach, share in BACK_FILL if away < reach)
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                if parks.contains(at):
                    continue
                if rng.random() < fill:
                    out += _lot(shape, at, begins(at, first) + int(rng.integers(5, 40)), fires, stony(at), away, rng, back=True)
                    sheds.append(shape)
                elif away < SUBURBS:
                    # An empty piece of the yard has a fruit tree, as long as no later house takes it.
                    yards.append((shape, begins(at, first)))
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            if garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, begins(garden.representative_point(), first)))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, stone: tuple[int, float], away: float,
         rng: np.random.Generator, back: bool = False) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them. One at
    the `back` of a yard is lower."""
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
            if throw > (OPEN_TOWN if away < TOWN else OPEN[first > 1800]):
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


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 965) -> list[Building]:
    """The settlements before the charter and the towns: the farmers of the loess, the Vistulans' strongholds, the
    settlements below Wawel and the market before the grid, laid out by rule."""
    ground = shapely.union_all([streets(geography, until=1300), closed])
    found = []
    for entry in geography["early"]:
        shape = place.area(entry["area"]) if "area" in entry else shapely.Point(place.spot(entry["at"])).buffer(entry["radius"], 12)
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        found.append(Quarter(entry["name"], shape, years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", 420)))
    houses = laid_out(found, ground, [], _early, turns=(-4500, 1000, 1241), rng=np.random.default_rng(seed),
                      lot=420, block=2600, lasts=(30, 90))
    return on_land(houses, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < -4000:
        # The long houses of the first farmers, of posts, wattle and clay, 20 to 40 metres long.
        house = shapely.affinity.rotate(shapely.box(-3.5, -rng.uniform(10, 18), 3.5, rng.uniform(10, 18)), rng.uniform(-25, 25))
        house = shapely.affinity.translate(house, *shape.centroid.coords[0])
        return roofed(Building(house if shape.buffer(6).contains(house) else part(shape, rng), "hut", rng.uniform(4.5, 6), start, end, seed=seed, paved=False), 1.1)
    if start < 1000:
        # Houses sunk into the ground and huts of posts, with a low roof of thatch or boards.
        return roofed(Building(part(shape, rng), "hut", rng.uniform(2.4, 3.6), start, end, seed=seed, paved=False), 0.9)
    if start < 1230 or rng.random() < 0.6:
        return roofed(Building(part(shape, rng), "log", rng.uniform(3.4, 5.5), start, end, seed=seed, paved=False), 1.0)
    # The first houses of stone in the market settlement and below Wawel, of which cellars survive.
    return roofed(Building(part(shape, rng), "medieval", rng.uniform(5, 8), start, end, seed=seed), 1.0)
