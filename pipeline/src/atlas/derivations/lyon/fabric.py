"""The houses of Lyon before today's.

Until the 10th century the places are laid out by rule (city/quarters.py), with the share of their lots that were built
on in each year: the traders' settlement at Vaise, the Gauls on the hill, the colony with its grid of streets, Condate at
the foot of the Croix-Rousse, the Canabae on the peninsula, and the late Roman town that drew down to the Saône. From then
on houses stand along today's streets, as most streets of the old city are medieval. `districts` in
content/lyon/geography.yaml says for each part of the city what share of its lots had a house in each year. Fires, the siege
of 1793, the flood of 1856 and the bombs of 1944 end houses (warsaw/war.py), and so do today's houses that take their ground.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, mansard, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import lanes, on_land
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.paris.fabric import _patch
from atlas.derivations.warsaw.war import Event, War
from atlas.importers.osm import Feature

# Half the width of the streets that houses line, in metres: today's kinds, and inside the old walls, where most streets
# stayed as narrow as in the Middle Ages.
STREETS = {"trunk": 10, "primary": 9, "secondary": 8, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5, "pedestrian": 5}
NARROW = 3.6
# Metres along the street and behind it: a house of the old city, a tenement of the 19th century, and a house further out.
OLD, NEW, FAR = (9.0, 15.0), (16.0, 13.0), (17.0, 11.0)
YARD, BACK = 6.0, (11.0, 8.0)
SMALLEST = 250
# A house of timber or stone lasted about this long before another took its place, and a house of the 19th century until today's.
LASTS = (130, 300)
TENEMENTS = 1800
# Reached: a place counts as part of the city from when this share of its lots was built on.
REACHED = 0.3
# The share of the houses of a new quarter that did not wait for their block to be built up.
ALONE = 0.2
# The colony, the fire of the year 65, the battle of 197 and the end of Roman rule: houses changed with them.
TURNS = (-42, 65, 197, 460)
COLONY = ("The first colony", "The colony")
# Quarters of the 19th century with blocks as high as the old city's, and those where silk weavers' looms, up to four
# metres high, made every floor tall.
WEAVERS = ("The lower slopes", "The slopes of the Croix-Rousse", "The plateau of the Croix-Rousse")
TALL = (*WEAVERS, "Perrache", "Behind the vaults", "Around Place Morand", "Les Brotteaux", "La Guillotière", "Vaise")


@dataclass
class District:
    """A part of the city with the share of its lots that had a house in each year. The first one that holds a place counts."""

    quarter: Quarter
    inside: object
    old: bool

    def reached(self) -> int | None:
        on = np.flatnonzero(self.quarter.shares >= REACHED)
        return int(self.quarter.years[on[0]]) if len(on) else None


def districts(entries: list[dict]) -> list[District]:
    out = []
    for entry in entries:
        # What was built on at the end stays so, until the war or today's house takes the lot.
        levels = [*entry["levels"], (place.NOW, entry["levels"][-1][1])]
        years = np.array([place.year(y) for y, _ in levels])
        shape = place.area(entry["area"])
        out.append(District(Quarter(entry["name"], shape, years, np.array([s for _, s in levels], float), 0, entry.get("slack", 8)), prep(shape), bool(entry.get("old"))))
    return out


class Reached:
    """When the city reached a place, for the years of today's houses (modern.py)."""

    def __init__(self, found: list[District]):
        self.found = found

    def at(self, point: shapely.Point) -> District | None:
        return next((d for d in self.found if d.inside.contains(point)), None)

    def year(self, point: shapely.Point) -> int | None:
        district = self.at(point)
        return district.reached() if district else None


def quarters(entries: list[dict]) -> list[Quarter]:
    """The places of `early`, each with its own land. What two of them hold in the same years belongs to the first."""
    out, before = [], []
    for entry in entries:
        shape = place.area(entry["area"])
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        first, last = int(years[0]), int(years[-1])
        own = shape.difference(shapely.union_all([s for s, start, end in before if start < last and first < end]))
        out.append(Quarter(entry["name"], own, years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", 360), entry.get("slack", 8)))
        before.append((shape, first, last))
    return out


def early(geography: dict, closed: BaseGeometry, dry: Dry, war: War, seed: int = 43) -> list[Building]:
    """The villages, towns and forts before houses line today's streets."""
    rng = np.random.default_rng(seed)
    ground = shapely.union_all([streets(geography, until=500), closed])
    houses = laid_out(quarters(geography["early"]), ground, geography["gardens"], _early, turns=TURNS, rng=rng, lot=420, block=5200, lasts=(90, 220))
    out = []
    for b in houses:
        first = next(iter(war.spans(b.shape.centroid, b.start, b.end, rng)))
        b.end = first[1]
        if b.end - b.start >= 4:
            out.append(b)
    return on_land(out, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < -45:
        # Houses of posts and clay under thatch.
        return roofed(Building(part(shape, rng), "danish_thatched", rng.uniform(2.2, 3), start, end, seed=seed, paved=False), 0.95)
    if start >= 480:
        # Timber and clay, and rooms of Roman houses still lived in.
        if start < 750 and rng.random() < 0.4:
            return roofed(Building(part(shape, rng), "house", rng.uniform(3.5, 6), start, end, seed=seed), 0.4)
        return roofed(Building(part(shape, rng), "timbered" if rng.random() < 0.6 else "danish_thatched", rng.uniform(2.8, 4.6), start, end, seed=seed, paved=False), 0.8)
    if quarter.name in COLONY:
        # The first houses had walls of clay and timber. Larger ones stood around a court, on terraces up the slope.
        if shape.area > 380 and rng.random() < 0.55:
            return roofed(Building(courtyard(shape, rng.uniform(5.5, 7.5)), "domus", rng.uniform(3.8, 5) if start < 14 else rng.uniform(4.5, 7.5), start, end, seed=seed), 0.42)
        if 60 <= start < 300 and rng.random() < 0.25:
            return roofed(Building(shape, "insula", rng.uniform(9, 13), start, end, seed=seed), 0.42)
        return roofed(Building(shape, "house", rng.uniform(3.6, 5) if start < 14 else rng.uniform(5, 8.5), start, end, seed=seed), 0.42)
    if quarter.name in ("The Canabae", "Condate") and shape.area > 420 and rng.random() < 0.4:
        # Merchants' houses with courts and mosaics, beside their storehouses.
        return roofed(Building(courtyard(shape, rng.uniform(5.5, 7)), "domus", rng.uniform(4.5, 6.5), start, end, seed=seed), 0.42)
    return roofed(Building(part(shape, rng), "house", rng.uniform(3.4, 6), start, end, seed=seed), 0.42)


def blocks(features: list[Feature], geography: dict, grown: BaseGeometry, closed: BaseGeometry, inner: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets inside the city of 1935, without the streets that were cut later."""
    later = {entry["street"] for entry in geography["opened"]}
    near = prep(inner)
    strips = []
    for f in features:
        half = STREETS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("name") in later or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        line = place.plane(f.shape)
        if line.length > 6:
            strips.append(line.buffer(min(half, NARROW) if near.contains(line.centroid) else half, quad_segs=2))
    ground = shapely.union_all([streets({"streets": [s for s in geography["streets"] if place.year(s["to"]) > 1000 and s["surface"] == "stone"]}, until=1900), closed, *strips])
    found = [p for p in place.polygons(grown.difference(ground)) if p.area > SMALLEST]
    return [q for p in found for q in (lanes(p, apart=70) if near.contains(p.representative_point()) else lanes(p, apart=100)) if q.area > SMALLEST]


def lined(features: list[Feature], geography: dict, found: list[District], closed: BaseGeometry, green: BaseGeometry, dry: Dry, inner: BaseGeometry, war: War,
          seed: int = 1076) -> tuple[list[Building], list[tuple[shapely.Polygon, int]], list[tuple[Building, Event]]]:
    """The houses along today's streets in the years their district had them, the gardens inside the blocks with the year they
    began, and the houses that a fire, a sack or the war ended."""
    rng = np.random.default_rng(seed)
    grown = shapely.union_all([d.quarter.area for d in found])
    reached = Reached(found)
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    out: list[Building] = []
    ended: list[tuple[Building, Event]] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def lot(shape: shapely.Polygon, at: shapely.Point, rank: float, back: bool = False) -> None:
        district = reached.at(at)
        if district is None:
            return
        for start, end in district.quarter.spans(rank, rng):
            for opened, gone, garden in gardens:
                if garden.contains(at) and opened < end and start < gone:
                    # A garden or a churchyard keeps its ground free while it is there.
                    start, end = (gone, end) if start >= opened else (start, opened)
            if back:
                start = max(start, 1300) + int(rng.integers(0, 60))
            for first, last, event in war.spans(at, start, end, rng):
                newest = None
                while last - first >= 8:
                    until = last if last - first < LASTS[1] or first > TENEMENTS else first + int(rng.integers(*LASTS))
                    until = last if until > TENEMENTS + 40 else until
                    newest = _house(shape, first, until, district, rng)
                    if back:
                        newest.height *= 0.7
                    out.append(newest)
                    first = until
                if event is not None and newest is not None and newest.end == event.year:
                    ended.append((newest, event))

    near = prep(inner)
    for block in blocks(features, geography, grown, closed, inner):
        middle = block.representative_point()
        within = near.contains(middle)
        district = reached.at(middle)
        # New quarters fill up block by block, and the old town house by house.
        turn = None if district is None or district.old else rng.random()
        size = OLD if within else NEW if district is not None and district.quarter.name in TALL else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                lot(shape, at, rng.random() if turn is None or rng.random() < ALONE else float(np.clip(turn + rng.uniform(-0.08, 0.08), 0, 1)))
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                if not parks.contains(at) and rng.random() < 0.6:
                    lot(shape, at, 0.35 + 0.65 * rng.random(), back=True)
                    sheds.append(shape)
        if district is None:
            continue
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            if garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, district.reached() or 1900))
    kept = on_land(out, dry)
    alive = {id(b) for b in kept}
    return kept, yards, [(b, e) for b, e in ended if id(b) in alive]


def _house(shape: shapely.Polygon, start: int, end: int, district: District, rng: np.random.Generator) -> Building:
    seed, old, throw = int(rng.integers(1, 32000)), district.old, rng.random()
    weavers = district.quarter.name in WEAVERS
    if start < 1200:
        # Timber and clay, and a few houses of canons and merchants in stone.
        if old and throw < 0.15:
            return roofed(Building(shape, "medieval", rng.uniform(6, 9), start, end, seed=seed), 0.5)
        return roofed(Building(part(shape, rng), "timbered" if throw < 0.65 else "danish_thatched", rng.uniform(3, 5.5), start, end, seed=seed, paved=old), 0.8)
    if start < 1480:
        if old and throw < 0.5:
            return roofed(Building(shape, "medieval", rng.uniform(8, 13), start, end, seed=seed), 0.5)
        return roofed(Building(shape, "timbered", rng.uniform(6, 10) if old else rng.uniform(3.4, 6), start, end, seed=seed), 0.7)
    if start < 1660:
        # Plastered stone in warm colours under low roofs of hollow tiles, three to six floors high in the old city.
        return roofed(Building(shape, "tuscan", rng.uniform(10, 18) if old else rng.uniform(4, 7), start, end, seed=seed), 0.45)
    if start < 1865:
        height = rng.uniform(15, 21) if weavers and start >= 1790 else rng.uniform(13, 20) if old else rng.uniform(4, 9) if start < 1800 or district.quarter.name not in TALL else rng.uniform(8, 16)
        return roofed(Building(shape, "milanese" if old or weavers or height > 8 else "tuscan", height, start, end, seed=seed), 0.42)
    if start < 1915:
        if district.quarter.name in TALL and throw < 0.5:
            return mansard(Building(shape, "haussmann", rng.uniform(13, 18), start, end, seed=seed))
        return roofed(Building(shape, "milanese" if throw < 0.8 else "villa", rng.uniform(9, 16) if old or district.quarter.name in TALL else rng.uniform(5, 11), start, end, seed=seed), 0.42)
    return roofed(Building(shape, "gemeindebau", rng.uniform(8, 16), start, end, seed=seed), 0.42)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 920) -> list[Building]:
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
            found.append(Quarter(entry["name"], shape, years, shares * share, 520))
    return on_land(laid_out(found, closed, [], _village, turns=(1300,), rng=rng, lot=520, lasts=(90, 200)), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Farmhouses of rammed earth and of the yellow stone of the Monts d'Or, under hollow tiles.
    kind = "timbered" if start < 1300 and rng.random() < 0.6 else "danish_thatched" if start < 1300 else "tuscan"
    return roofed(Building(part(shape, rng), kind, rng.uniform(3.2, 6), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.45 if kind == "tuscan" else 0.85)
