"""The houses of Cahokia, St. Louis and the towns between them before today's.

The Native villages and the three precincts of Cahokia are laid out by rule (city/quarters.py), with the share of their
lots built on in each age. A house of the Mississippian time was a rectangle of some four by seven metres, with walls of
poles set in a trench and a steep roof of thatch. In the city the houses follow the grid that the plazas and mounds
share, about five degrees east of north. From 1764 houses stand along today's streets from the year the town reached a
place, and in the quarters whose streets are gone along streets laid out by rule (`lost`). They end when today's
buildings take their ground, when a quarter was cleared, or, where nothing followed them, some time after 1950, as both
cities lost most of their people. The heights and years of each house are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out, quarters, streets
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import lanes
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.paris.fabric import _patch
from atlas.importers.osm import Feature

# Half the width of the streets that houses line, in metres.
STREETS = {"trunk": 13, "primary": 12, "secondary": 11, "tertiary": 10, "unclassified": 8.5, "residential": 8.5, "living_street": 5, "pedestrian": 5}
SMALLEST = 250
# Metres along the street and behind it: a store downtown, a row house, a house of the East Side, and one further out.
CROWDED, ROW, NEAR, FAR = (9.0, 26.0), (7.6, 15.0), (9.0, 13.0), (13.0, 12.0)
# The share of the street front that was yards, gates and empty lots.
OPEN = {"downtown": 0.05, "south": 0.1, "north": 0.12, "eastside": 0.22, "out": 0.28}
LASTS = (45, 95)
# How far from today's houses the older ones of a small town stand, in metres.
TOWN = 85
# Blocks the towns reached later are left to today's houses, which take their years from the growth.
LINED_UNTIL = 1926
# The years in which houses without a successor were pulled down.
EMPTIED = (1950, 1975, 2016)
# The first American town: before it houses have the look of the French village.
AMERICAN, BRICK = 1806, 1838
# The share of the French village's lots on which nobody built before the Americans came: it had some 120 houses.
LATE = 0.72
# The grid of Cahokia: degrees its streets and mounds lean from north to east.
GRID = 5.0
# How long a house of poles and thatch stood before another was built on its place, in years.
POLES = (14, 32)
TURNS = (1050,)
# Metres from the edge of the Native city at which the houses stand as close as inside it.
EDGE = 190


def on_land(houses: list[Building], dry: Dry) -> list[Building]:
    """Nobody builds in a pond or a creek, so a house there waits until its ground is land. All houses at once, since they are many."""
    x, y = shapely.get_coordinates(shapely.centroid([b.shape for b in houses])).T if houses else np.empty((2, 0))
    since = np.full(len(houses), -100_000)
    for until, water in dry.ages:
        since = np.where(shapely.contains_xy(water, x, y), np.maximum(since, until), since)
    for b, year in zip(houses, since.tolist(), strict=True):
        if year > -100_000:
            b.start = max(b.start, year + b.seed % 12)
    return [b for b in houses if b.end - b.start >= 6]


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 1050) -> list[Building]:
    """The Native villages and the city."""
    rng = np.random.default_rng(seed)
    ground = shapely.union_all([streets(geography, until=1400), closed])
    found = quarters(geography["early"], 420)
    houses = laid_out(found, ground, [], _native, turns=TURNS, rng=rng, lot=420, block=2600, lasts=POLES)
    # The city thins out towards the country instead of ending at a line.
    whole = shapely.union_all([place.area(entry["area"]) for entry in geography["early"]]).buffer(150).buffer(-150)
    deep = shapely.distance(whole.boundary, shapely.centroid([h.shape for h in houses]))
    houses = [h for h, stays in zip(houses, rng.random(len(houses)) < 0.2 + deep / EDGE, strict=True) if stays]
    return on_land(houses, dry)


def _native(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    at = shape.centroid
    if start < 1040:
        # Small houses in pits around courts, turned every way.
        wide, long, turn = rng.uniform(2.8, 3.8), rng.uniform(4, 5.5), rng.uniform(0, 180)
    elif start >= 1600:
        # Long houses of the Illinois under arches of poles and mats of reeds.
        wide, long, turn = rng.uniform(5.5, 7), rng.uniform(12, 24), rng.uniform(-20, 20)
    else:
        # Houses grew over the generations, from about 16 square metres to 40 and more.
        grown = float(np.clip((start - 1050) / 200, 0, 1))
        wide, long = rng.uniform(3.6, 4.6) + grown * 1.6, rng.uniform(5.5, 7.5) + grown * 1.8
        turn = GRID + (90 if rng.random() < 0.5 else 0) + rng.normal(0, 2.5)
    house = shapely.geometry.polygon.orient(place.rectangle(at.x, at.y, wide, long, turn))
    return roofed(Building(house, "hut", rng.uniform(1.9, 2.5), start, end, seed=int(rng.integers(1, 32000))), 1.25)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1730) -> list[Building]:
    """The farmsteads, villages and small towns, until the cities swallowed them."""
    rng = np.random.default_rng(seed)
    groups: dict[str, list[Quarter]] = {}
    for entry in entries:
        x, y = place.spot(entry["at"])
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        middle, whole = (_patch(x, y, r * share, rng) for share in (0.6, 1.05))
        for share, shape in ((1.0, middle), (0.5, whole.difference(middle))):
            groups.setdefault(entry.get("kind", "town"), []).append(Quarter(entry["name"], shape, years, shares * share, 520, 4))
    out = []
    for kind, build, lasts in (("native", _native, POLES), ("french", _village, (50, 120)), ("town", _village, (50, 120))):
        out += laid_out(groups.get(kind, []), closed, [], build, turns=TURNS, rng=rng, lot=520, lasts=lasts)
    return on_land(out, dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    at = shape.centroid
    house = shapely.geometry.polygon.orient(place.rectangle(at.x, at.y, rng.uniform(6, 8), rng.uniform(8, 13), rng.normal(10, 6) + (90 if rng.random() < 0.5 else 0)))
    if start < 1810:
        # Houses of the French: upright logs, whitewashed, under steep hipped roofs that reach over a gallery.
        return roofed(Building(house, "whitewashed" if rng.random() < 0.6 else "wooden", rng.uniform(2.8, 3.6), start, end, seed=seed, paved=False), 1.1)
    return roofed(Building(house, "painted" if rng.random() < 0.7 else "redbrick", rng.uniform(3.6, 6.2), start, end, seed=seed, paved=False), 0.8)


def street_blocks(features: list[Feature], area: BaseGeometry, closed: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets in `area`."""
    strips = []
    for f in features:
        half = STREETS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        line = place.plane(f.shape)
        if line.length > 6:
            strips.append(line.buffer(half, quad_segs=2))
    found = shapely.union_all([closed, *strips])
    return [p for p in place.polygons(area.difference(found)) if p.area > SMALLEST]


def lost_blocks(entries: list[dict]) -> tuple[list[tuple[dict, shapely.Polygon]], list[dict]]:
    """The blocks and the streets of the quarters that were cleared, between the four corners of each."""
    blocks, ways = [], []
    for entry in entries:
        nw, ne, se, sw = (np.array(place.spot(p)) for p in entry["corners"])
        across, down = entry["across"], entry["down"]

        def at(u: float, v: float, nw=nw, ne=ne, se=se, sw=sw) -> np.ndarray:
            return (nw * (1 - u) + ne * u) * (1 - v) + (sw * (1 - u) + se * u) * v

        for i in range(across):
            for j in range(down):
                corners = [at(i / across, j / down), at((i + 1) / across, j / down), at((i + 1) / across, (j + 1) / down), at(i / across, (j + 1) / down)]
                block = shapely.geometry.polygon.orient(shapely.Polygon(corners).buffer(-8, join_style="mitre"))
                blocks += [(entry, p) for p in place.polygons(block) if p.area > SMALLEST]
        lines = [[at(i / across, v) for v in (0, 1)] for i in range(across + 1)] + [[at(u, j / down) for u in (0, 1)] for j in range(down + 1)]
        ways += [{"from": place.year(entry["from"]), "to": place.year(entry["to"]), "points": np.round(np.array(line), 1).tolist()} for line in lines]
    return blocks, ways


def lined(found: list[shapely.Polygon], lost: list[tuple[dict, shapely.Polygon]], geography: dict, growth: Growth, green: BaseGeometry, dry: Dry, zones: dict,
          standing: cKDTree | None = None, seed: int = 1764) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the towns from 1764 to LINED_UNTIL, until something later needs their ground, and the yards behind
    them with the year they began. Outside the two cities a street has old houses only where some of today's (`standing`)
    are near, since those towns have not shrunk, and the land between them was never built on."""
    rng = np.random.default_rng(seed)
    fires = Fires(geography["fires"])
    parks, gone = prep(green), prep(shapely.union_all([place.area(entry["corners"]) for entry in geography["lost"]]))
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def where(at: shapely.Point) -> str:
        return next((name for name in ("downtown", "south", "north", "eastside") if zones[name].contains(at)), "out")

    def empty(at: shapely.Point, zone: str) -> bool:
        return zone == "out" and standing is not None and standing.query((at.x, at.y))[0] > TOWN

    jobs = [(None, block) for block in found] + list(lost)
    for entry, whole in jobs:
        middle = whole.representative_point()
        reached = growth.year(middle)
        if reached is None or (entry is None and gone.contains(middle)):
            continue
        zone = entry["zone"] if entry else where(middle)
        if reached > LINED_UNTIL:
            yards += [(garden, reached + int(rng.integers(0, 15))) for garden in place.polygons(whole.buffer(-(FAR[1] + 3), join_style="mitre"))
                      if garden.area > 80 and not parks.contains(garden.representative_point()) and not empty(garden.representative_point(), zone)]
            continue
        last = place.year(entry["to"]) if entry else place.NOW
        size = CROWDED if zone == "downtown" else ROW if zone in ("south", "north") else NEAR if zone == "eastside" else FAR
        for block in (lanes(whole, apart=125) if whole.area > 40_000 else [whole]):
            for shape in rows(block, *size, rng):
                at = shape.centroid
                # Today's parks took the ground of quarters that were cleared.
                if rng.random() < OPEN[zone] or (entry is None and parks.contains(at)) or empty(at, zone):
                    continue
                # Downtown the outlines of the growth are drawn lot by lot.
                own = growth.year(at) if zone == "downtown" else reached
                if own is None:
                    continue
                if own < AMERICAN and rng.random() < LATE:
                    # The French village had few houses, on large lots.
                    own = int(rng.integers(AMERICAN, 1836))
                until = min(last, int(rng.triangular(*EMPTIED)))
                out += _lot(shape, at, own + int(rng.integers(0, 14)), until, fires, zone, rng)
            for garden in place.polygons(block.buffer(-(size[1] + 3), join_style="mitre")):
                if garden.area > 80 and (entry or not parks.contains(garden.representative_point())) and not empty(garden.representative_point(), zone):
                    yards.append((garden, reached + int(rng.integers(0, 14))))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, end: int, fires: Fires, zone: str, rng: np.random.Generator) -> list[Building]:
    """One house after another on a lot, from when the town reached it."""
    out = []
    for first, last in fires.spans(at, start, end, rng):
        while last - first >= 6:
            until = first + int(rng.integers(*LASTS))
            if first < AMERICAN - 5 or zone == "downtown":
                until = min(until, max(first + 20, 1812 + int(rng.integers(0, 40)))) if first < AMERICAN else until
            elif first > 1845:
                until = last
            until = last if last - until < 20 else until
            out.append(_house(shape, first, until, zone, rng))
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, zone: str, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < AMERICAN:
        # The French village: houses of posts, and a few of stone, with galleries under steep hipped roofs.
        house = part(part(shape, rng), rng) if shape.area > 160 else part(shape, rng)
        return roofed(Building(house, "whitewashed" if rng.random() < 0.6 else "wooden", rng.uniform(3, 4), start, end, seed=seed, paved=False), 1.1)
    if start < BRICK:
        kind = "georgian" if rng.random() < 0.5 else "painted"
        return roofed(Building(part(shape, rng), kind, rng.uniform(5, 8), start, end, seed=seed), 0.6)
    if zone == "downtown":
        if start < 1885:
            # Warehouses and stores of brick with fronts of cast iron, three to five storeys high.
            return Building(shape, "victorian" if rng.random() < 0.55 else "redbrick", rng.uniform(11, 18), start, end, seed=seed)
        return Building(shape, "portland" if rng.random() < 0.35 else "redbrick", rng.triangular(12, 18, 38), start, end, seed=seed)
    if zone in ("south", "north"):
        # Houses of red brick from the clay under the city, of two storeys, flat or with a mansard.
        house = Building(part(shape, rng), "redbrick", rng.uniform(6.5, 9.5), start, end, seed=seed)
        return roofed(house, 0.7) if rng.random() < 0.4 else house
    if zone == "eastside":
        return roofed(Building(part(shape, rng), "painted" if rng.random() < 0.65 else "redbrick", rng.uniform(4, 7), start, end, seed=seed), 0.6)
    return roofed(Building(part(shape, rng), "redbrick" if at_missouri(shape) and rng.random() < 0.75 else "painted", rng.uniform(4, 6.5), start, end, seed=seed), 0.6)


def at_missouri(shape: BaseGeometry) -> bool:
    """Whether a house stands west of the river, where brick was the rule."""
    x, y = shape.centroid.coords[0]
    return x < (-8_200 if y < 0 else -8_200 - y * 0.18)
