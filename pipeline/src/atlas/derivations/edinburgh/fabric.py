"""The houses of Edinburgh, the Canongate and Leith before today's.

Before the burgh the huts on the Castle Rock, the forts on Arthur's Seat and the Roman forts at Cramond and Inveresk are
laid out by rule (city/quarters.py), with the share of their lots built on in each age. From the 12th century houses
stand along today's streets and closes from the year the town reached a place, until today's houses take their ground.
The closes that run down from the High Street to the Cowgate and the Nor' Loch are still where they were in the 16th
century, so in the Old Town each strip between two closes holds a row of houses on both sides, as on the old plans.
Their looks follow the town's history: timber and thatch at first, stone below and timber above after the burnings of
1385 and 1544, tall lands of harled rubble from the 17th century, and ashlar from the New Town on. The heights and
years of each house are estimates.
"""

from __future__ import annotations

import re

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.budapest.fabric import quarters
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import lanes, on_land
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.paris.fabric import _patch
from atlas.importers.osm import Feature

# Half the width of the streets that houses line, in metres, and of the closes and wynds of the Old Town.
STREETS = {"trunk": 10, "primary": 9, "secondary": 8, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5, "pedestrian": 5}
CLOSES = {"footway": 1.3, "steps": 1.3, "path": 1.3, "pedestrian": 2.0, "service": 2.2}
CLOSE = re.compile(r"\b(Close|Wynd|Court|Entry|Stair|Vennel|Row|Yard)\b")
# Metres along the street and behind it: a land in the Old Town or old Leith, a house of the New Town and the Southside,
# and one further out.
CROWDED, NEAR, FAR = (8.0, 11.0), (8.5, 12.0), (12.0, 10.0)
# The share of the street front that was pends, yards and gardens, before the New Town and with it.
OPEN = (0.3, 0.06)
YARD, BACK = 5.0, (9.0, 7.0)
SMALLEST = 120
# A house lasted about this long before a larger one took its place.
LASTS = (90, 170)
# The English burnings of 1385 and 1544 and the siege of Leith in 1560.
TURNS = (1385, 1544, 1560)
CROWDED_ZONES = ("castle", "oldtown", "leith")
NEAR_ZONES = ("firstnewtown", "secondnewtown", "westend", "southside")
FARMS = (((1150, 1350, 1450, 1700), 140, (12, 20)), ((1600, 1750, 1850, 1960), 200, (14, 26)))


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 600) -> list[Building]:
    """The huts on the Castle Rock, the forts on Arthur's Seat and the Roman forts with their villages."""
    ground = shapely.union_all([streets(geography, until=1100), closed])
    houses = laid_out(quarters(geography["early"], {}), ground, [], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=300, block=2400, lasts=(60, 160))
    return on_land(houses, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if quarter.name.startswith("The fort at"):
        # Barracks, granaries and the headquarters of stone under tiles, in long rows.
        return roofed(Building(shape, "brick", rng.uniform(5, 7), start, end, seed=seed), 0.4)
    if 100 < start < 400:
        # Strip houses of timber and wattle along the road outside the gate.
        return roofed(Building(part(shape, rng), "house", rng.uniform(3.6, 5.5), start, end, seed=seed, paved=False), 0.8)
    # Round and long houses of posts, wattle and turf under thatch.
    return roofed(Building(part(shape, rng), "hut", rng.uniform(2.6, 4), start, end, seed=seed, paved=False), 1.0)


def blocks(features: list[Feature], geography: dict, grown: BaseGeometry, closed: BaseGeometry, zones: dict) -> list[shapely.Polygon]:
    """The land between today's streets inside the town of 1965, without the streets cut later, and in the Old Town
    between its closes, cut by lanes."""
    return lanes_in(street_blocks(features, geography, grown, closed, zones), zones)


def lanes_in(found: list[shapely.Polygon], zones: dict) -> list[shapely.Polygon]:
    """Blocks cut by lanes, closer together in the Old Town and old Leith."""
    old = prep(shapely.union_all([zones["oldtown"], zones["leith"]]))
    return [q for p in found for q in (lanes(p, apart=50) if old.contains(p.representative_point()) else lanes(p, apart=90)) if q.area > SMALLEST]


def street_blocks(features: list[Feature], geography: dict, area: BaseGeometry, closed: BaseGeometry, zones: dict) -> list[shapely.Polygon]:
    """The land between today's streets in `area`, without the streets cut later, and in the Old Town between its
    closes."""
    later = {entry["street"] for entry in geography["opened"]}
    old = prep(shapely.union_all([zones["oldtown"], zones["leith"]]))
    strips = []
    for f in features:
        kind = f.tags.get("highway", "")
        if f.shape.geom_type != "LineString" or f.tags.get("name") in later or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        half = STREETS.get(kind)
        close = kind in CLOSES and (CLOSE.search(f.tags.get("name", "")) or kind in ("footway", "steps"))
        if half is None and not close:
            continue
        line = place.plane(f.shape)
        if close and half is None:
            if not old.contains(line.centroid):
                continue
            half = CLOSES[kind]
        if line.length > 6:
            strips.append(line.buffer(half, quad_segs=2))
    ground = shapely.union_all([streets(geography, until=1900), closed, *strips])
    return [p for p in place.polygons(area.difference(ground)) if p.area > SMALLEST]


def in_town(found: list[shapely.Polygon], grown: BaseGeometry) -> list[shapely.Polygon]:
    """The street blocks whose middle the town reached, whole, so that its edge follows the streets."""
    reached = prep(grown)
    return [block for block in found if reached.contains(block.representative_point())]


def lined(found: list[shapely.Polygon], geography: dict, growth_entries: list[dict], green: BaseGeometry, dry: Dry, zones: dict,
          seed: int = 1128) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from the 12th century on, until something later needs their ground, and the gardens
    behind them with the year they began. `found` are the street blocks; each the town reached is built on whole, from
    the year it reached the block's middle."""
    rng = np.random.default_rng(seed)
    growth = Growth(growth_entries, rng, before=30)
    last = place.year(growth_entries[-1]["year"])
    grown = shapely.union_all([place.area(a) for entry in growth_entries for a in entry["areas"]])
    fires = Fires(geography["fires"])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    prepared = {name: prep(shape) for name, shape in zones.items()}
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int, crowded: bool) -> int:
        # In the old burghs the town's outlines are drawn lot by lot; elsewhere a block was built up within a few years.
        start = max(growth.year(at) or first, first - 30) if crowded else first + int(rng.integers(0, 15))
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 30))
        return start

    def where(at: shapely.Point) -> str:
        for name in (*CROWDED_ZONES, *NEAR_ZONES):
            if prepared[name].contains(at):
                return name
        return "out"

    pieces = []
    for whole in in_town(found, grown):
        reached = growth.year(whole.representative_point()) or last
        pieces += [(piece, reached) for piece in lanes_in([whole], zones)]
    for block, reached in pieces:
        middle = block.representative_point()
        zone = where(middle)
        crowded = zone in CROWDED_ZONES
        first = (growth.year(middle) or reached) if crowded else reached
        size = CROWDED if crowded else NEAR if zone in NEAR_ZONES else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                out += _lot(shape, at, begins(at, first, crowded), fires, zone, rng)
        sheds = []
        if zone in CROWDED_ZONES:
            # Backlands: more houses down the closes behind the street front.
            for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
                for shape in rows(yard, *BACK, rng):
                    at = shape.centroid
                    if rng.random() < 0.7 and not parks.contains(at):
                        out += _lot(shape, at, begins(at, first, crowded) + int(rng.integers(10, 80)), fires, zone, rng, back=True)
                        sheds.append(shape)
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            if garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, begins(garden.representative_point(), first, crowded)))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, zone: str, rng: np.random.Generator, back: bool = False) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them."""
    out = []
    throw = rng.random()
    crowded = zone in CROWDED_ZONES
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            until = last if last - first < LASTS[1] or first > 1870 else first + int(rng.integers(*LASTS))
            if throw > OPEN[first > 1767] * (0.4 if crowded else 1):
                house = _house(shape, first, min(until, last), zone, rng)
                if back:
                    house.height *= 0.8
                out.append(house)
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, zone: str, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    crowded, burgh = zone in CROWDED_ZONES, zone in ("castle", "oldtown")
    if start < 1400:
        # Houses of timber, wattle and clay under thatch, of one or two storeys.
        return roofed(Building(part(shape, rng), "house", rng.uniform(4, 7) if crowded else rng.uniform(3.5, 5.5), start, end, seed=seed, paved=False), 0.9)
    if start < 1600:
        # Stone below and timber galleries and fronts above, of three to five storeys in the burgh.
        tall = rng.uniform(9, 15) if burgh else rng.uniform(6, 10) if crowded else rng.uniform(4, 7)
        return roofed(Building(shape if crowded else part(shape, rng), "timbered", tall, start, end, seed=seed), 0.8)
    if start < 1767:
        # Lands of rubble under lime harl, of five to eight storeys on the High Street and more at the back down the slope.
        tall = rng.uniform(15, 24) if burgh else rng.uniform(8, 14) if crowded else rng.uniform(5, 8)
        return roofed(Building(shape if crowded else part(shape, rng), "harled", tall, start, end, seed=seed), 0.7)
    if start < 1870:
        if crowded:
            return roofed(Building(shape, "harled" if rng.random() < 0.6 else "ashlar", rng.uniform(13, 20) if burgh else rng.uniform(9, 15), start, end, seed=seed), 0.6)
        # Terraces of ashlar of three storeys over a basement, with an attic under slate.
        return roofed(Building(shape, "ashlar", rng.uniform(12, 16) if zone in NEAR_ZONES else rng.uniform(7, 11), start, end, seed=seed), 0.5)
    # Tenements of four storeys, sandstone under slate.
    return roofed(Building(shape, "ashlar", rng.uniform(15, 21) if crowded or zone in NEAR_ZONES else rng.uniform(13, 17), start, end, seed=seed), 0.5)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1300) -> list[Building]:
    """The villages around the town, until the city swallowed them."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        middle, whole = (_patch(x, y, r * share, rng) for share in (0.6, 1.05))
        for share, shape in ((1.0, middle), (0.5, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, 420))
    return on_land(laid_out(found, closed, [], _village, turns=TURNS, rng=rng, lot=420, lasts=(80, 180)), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 1650:
        # Low cottages of rubble and clay under thatch.
        return roofed(Building(part(shape, rng), "house", rng.uniform(3.4, 5), start, end, seed=seed, paved=False), 0.9)
    # Harled houses of one and two storeys under pantiles and slate.
    return roofed(Building(part(shape, rng), "harled", rng.uniform(4.5, 8), start, end, seed=seed, paved=False), 0.7)
