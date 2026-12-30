"""The houses of Cologne before today's.

Until the 10th century the places are laid out by rule (city/quarters.py), with the share of their lots that were built
on in each year: the village of the first farmers at Lindenthal, farms of the Iron Age, the town of the Ubii, the Roman
colony with its grid of streets, its suburbs and forts, and the small Frankish town inside the old walls. From then on
houses stand along today's streets, as most streets inside the wall of 1180 are medieval. `districts` in
content/cologne/geography.yaml says for each part of the city what share of its lots had a house in each year, so that
the vineyards and gardens behind the wall fill up only in the 19th century, and the New Town after 1881. Sacks, fires and
the war end houses (warsaw/war.py), and so do today's houses that take their ground.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import lanes, on_land
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.paris.fabric import _patch
from atlas.derivations.warsaw.war import Event, War
from atlas.importers.osm import Feature

# Half the width of the streets that houses line, in metres: today's kinds, and inside the wall of 1180, where the streets
# were as narrow as their names until the war.
STREETS = {"trunk": 10, "primary": 9, "secondary": 8, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5, "pedestrian": 5}
NARROW = 4.2
# Metres along the street and behind it: a gabled house inside the wall, a tenement of the New Town, and a house further out.
OLD, NEW, FAR = (9.0, 14.0), (14.0, 13.0), (17.0, 11.0)
YARD, BACK = 6.0, (11.0, 8.0)
SMALLEST = 250
# A house of timber or stone lasted about this long before another took its place, and a tenement until the war or today.
LASTS = (110, 260)
TENEMENTS = 1865
# Reached: a place counts as part of the city from when this share of its lots was built on.
REACHED = 0.3
# The Frankish sack of 355 and the end of Roman rule: houses changed with them.
TURNS = (355, 460)
ROMAN = ("The colony, east", "The colony, west", "The island in the harbour", "The northern suburb", "The southern suburb", "The western suburb", "Divitia", "The fleet's fort")
STONE_AGE = -4000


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


def early(geography: dict, closed: BaseGeometry, dry: Dry, war: War, seed: int = 50) -> list[Building]:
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
    if start < STONE_AGE:
        # Long houses of posts and wattle under one roof of thatch, side by side from north-west to south-east.
        x, y = shape.centroid.coords[0]
        long = place.rectangle(x, y, rng.uniform(5.5, 7), rng.uniform(12, 30), -35 + rng.uniform(-8, 8))
        return roofed(Building(shapely.geometry.polygon.orient(long), "danish_thatched", 2.2, start, end, seed=seed, paved=False), 0.95)
    if start < 40 or quarter.name not in ROMAN:
        # Houses of timber and clay: of the Ubii, the Franks and the farmers around.
        town = quarter.name == "The Frankish town"
        if town and start < 700 and rng.random() < 0.35:
            # Rooms of Roman houses still lived in.
            return roofed(Building(part(shape, rng), "house", rng.uniform(3.5, 5.5), start, end, seed=seed), 0.4)
        return roofed(Building(part(shape, rng), "timbered" if town and start >= 700 else "danish_thatched", rng.uniform(2.6, 4.2), start, end, seed=seed, paved=False), 0.9)
    if quarter.name in ("Divitia", "The fleet's fort"):
        return roofed(Building(shape, "house", rng.uniform(4, 5), start, end, seed=seed), 0.42)
    if quarter.name.startswith("The colony"):
        # Houses around courts on whole lots, and narrower ones with shops at the street, under red tiles.
        if shape.area > 380 and rng.random() < 0.7:
            return roofed(Building(courtyard(shape, rng.uniform(5.5, 7.5)), "domus", rng.uniform(4.5, 7.5), start, end, seed=seed), 0.42)
        return roofed(Building(shape, "house", rng.uniform(5, 8.5), start, end, seed=seed), 0.42)
    # Strip houses along the roads out of the town, workshops of potters and glassmakers behind.
    return roofed(Building(part(shape, rng), "house", rng.uniform(3.4, 5.2), start, end, seed=seed), 0.45)


def blocks(features: list[Feature], geography: dict, grown: BaseGeometry, closed: BaseGeometry, inner: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets inside the city of 1939, without the streets that were cut later."""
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
    ground = shapely.union_all([streets({"streets": [s for s in geography["streets"] if place.year(s["to"]) > 1000]}, until=1900), closed, *strips])
    found = [p for p in place.polygons(grown.difference(ground)) if p.area > SMALLEST]
    return [q for p in found for q in (lanes(p, apart=70) if near.contains(p.representative_point()) else lanes(p, apart=100)) if q.area > SMALLEST]


def lined(features: list[Feature], geography: dict, found: list[District], closed: BaseGeometry, green: BaseGeometry, dry: Dry, inner: BaseGeometry, war: War,
          seed: int = 1180, house: Callable[..., Building] | None = None) -> tuple[list[Building], list[tuple[shapely.Polygon, int]], list[tuple[Building, Event]]]:
    """The houses along today's streets in the years their district had them, the gardens inside the blocks with the year they
    began, and the houses that a fire, a sack or the war ended. Another town gives its own `house`."""
    house = house or _house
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
                    until = last if until > 1939 else until
                    newest = house(shape, first, until, district.old, rng)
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
        size = OLD if within else NEW if district is not None and district.quarter.name.startswith("The New Town") else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                lot(shape, at, rng.random())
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


def _house(shape: shapely.Polygon, start: int, end: int, old: bool, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    throw = rng.random()
    if start < 1200:
        # Timber and clay, and a few houses of merchants in stone.
        if old and throw < 0.12:
            return roofed(Building(shape, "medieval", rng.uniform(7, 10), start, end, seed=seed), 0.9)
        return roofed(Building(part(shape, rng), "timbered" if throw < 0.6 else "danish_thatched", rng.uniform(3, 5.5), start, end, seed=seed, paved=old), 1.0)
    if start < 1560:
        if old and throw < 0.4:
            return roofed(Building(shape, "medieval", rng.uniform(8.5, 13), start, end, seed=seed), 1.0)
        return roofed(Building(shape, "timbered", rng.uniform(6.5, 11) if old else rng.uniform(3.4, 6), start, end, seed=seed), 1.0)
    if start < 1800:
        # Narrow houses of brick and stone with stepped or curved gables to the street, and plastered timber.
        if old and throw < 0.45:
            return roofed(Building(shape, "flemish", rng.uniform(9, 13.5), start, end, seed=seed), 1.0)
        return roofed(Building(shape, "plastered" if throw < 0.8 else "timbered", rng.uniform(7.5, 12) if old else rng.uniform(4, 6.5), start, end, seed=seed), 0.9)
    if start < TENEMENTS:
        return roofed(Building(shape, "biedermeier", rng.uniform(9, 14) if old else rng.uniform(6, 9), start, end, seed=seed), 0.5)
    if start < 1919:
        return roofed(Building(shape, "gruenderzeit", rng.uniform(13, 20) if old else rng.uniform(11, 18), start, end, seed=seed), 0.4)
    return roofed(Building(shape, "gemeindebau", rng.uniform(11, 16), start, end, seed=seed), 0.45)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 795, house: Callable[..., Building] | None = None) -> list[Building]:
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
    return on_land(laid_out(found, closed, [], house or _village, turns=(1794,), rng=rng, lot=520, lasts=(90, 200)), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Farmhouses of timber and clay, under thatch until tiles replaced it in the 19th century.
    kind = "timbered" if start >= 1300 and rng.random() < 0.7 else "danish_thatched"
    if start >= 1830:
        kind = "danish_brick" if rng.random() < 0.6 else "timbered"
    return roofed(Building(part(shape, rng), kind, rng.uniform(3.2, 5.2), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.95)
