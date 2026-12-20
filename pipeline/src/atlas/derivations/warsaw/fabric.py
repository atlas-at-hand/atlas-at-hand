"""The houses of Warsaw before today's.

Before the 18th century the towns and suburbs are laid out by rule (city/quarters.py), with the share of their lots that
were built on in each year: the forts of Bródno and Jazdów, the Old and New Towns, the Kraków suburb, Praga and Solec.
The Swedish wars of 1655 to 1657 and the storming of Praga in 1794 empty them for a time. From the year the city reached
a place, houses stand along today's streets, with gaps for yards, until today's houses take their ground or the war
ends them (war.py): wooden houses and small brick houses first, tenements of four to six storeys from the 1860s. Where
the Old Town, the New Town and the Royal Route were built again after 1944, today's houses stand for the old ones
(modern.py), so none are laid out there.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import lanes, on_land
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.warsaw.war import Event, War
from atlas.importers.osm import Feature

# Half the width of the streets that houses line, in metres.
STREETS = {"trunk": 10, "primary": 9, "secondary": 8, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5, "pedestrian": 5}
# Metres along the street and behind it: a house in the inner city, inside the ramparts of 1770, and further out.
CROWDED, NEAR, FAR = (14.0, 13.0), (16.0, 11.0), (21.0, 10.0)
# The share of the street front that was gates, yards and gardens, before the tenements and with them.
OPEN = (0.4, 0.08)
YARD, BACK = 6.0, (11.0, 8.0)
SMALLEST = 250
# A wooden or small brick house lasted about this long before a larger one took its place.
LASTS = (50, 120)
# The Swedish wars and the storming of Praga: the towns changed with each.
TURNS = (1656, 1794)
# Tenements of brick replaced the wooden and low houses from about this year.
TENEMENTS = 1865


def quarters(entries: list[dict]) -> list[Quarter]:
    """The places of `early`, each with its own land. What two of them hold belongs to the first."""
    out, before = [], shapely.Polygon()
    for entry in entries:
        shape = place.area(entry["area"])
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        out.append(Quarter(entry["name"], shape.difference(before), years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", 360)))
        before = before.union(shape)
    return out


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 1300) -> list[Building]:
    """The forts, towns and suburbs before the city reached them along today's streets."""
    ground = shapely.union_all([streets(geography, until=1800), closed])
    houses = laid_out(quarters(geography["early"]), ground, geography["gardens"], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=340, block=2600, lasts=(60, 160))
    return on_land(houses, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 1300:
        # Houses of logs under thatch inside the forts' ramparts.
        return roofed(Building(part(shape, rng), "log", rng.uniform(2.8, 4.2), start, end, seed=seed, paved=False), 1.0)
    walled = quarter.name in ("The Old Town", "The New Town")
    if walled and start >= 1400:
        # Narrow houses of brick, three or four storeys high in the Old Town after the fire of 1607.
        kind = "medieval" if start < 1607 else "biedermeier"
        tall = rng.uniform(9, 14) if start < 1607 else rng.uniform(12, 17)
        return roofed(Building(shape, kind, tall if quarter.name == "The Old Town" else tall * 0.75, start, end, seed=seed), 0.9)
    if quarter.name == "The Kraków suburb" and start >= 1550 and rng.random() < 0.4:
        # Manors and the first palaces of the magnates along the road to the castle.
        return roofed(Building(shape, "biedermeier", rng.uniform(8, 12), start, end, seed=seed), 0.6)
    # Wooden houses of the suburbs, Praga and the fishermen's Solec.
    return roofed(Building(part(shape, rng), "log", rng.uniform(3.4, 5.5), start, end, seed=seed, paved=walled), 0.8)


def blocks(features: list[Feature], geography: dict, grown: BaseGeometry, closed: BaseGeometry, inner: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets inside the city of 1939, without the streets that were cut later."""
    later = {entry["street"] for entry in geography["opened"]}
    strips = []
    for f in features:
        half = STREETS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("name") in later or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        line = place.plane(f.shape)
        if line.length > 6:
            strips.append(line.buffer(half, quad_segs=2))
    ground = shapely.union_all([streets(geography, until=1900), closed, *strips])
    found = [p for p in place.polygons(grown.difference(ground)) if p.area > SMALLEST]
    return [q for p in found for q in (lanes(p) if inner.contains(p.representative_point()) else lanes(p, apart=100)) if q.area > SMALLEST]


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry, zones: dict, war: War,
          seed: int = 1770) -> tuple[list[Building], list[tuple[shapely.Polygon, int]], list[tuple[Building, Event]]]:
    """The houses along today's streets from the year the city reached them, until something later needs their ground,
    the gardens inside the blocks with the year they began, and the houses that the war ended."""
    rng = np.random.default_rng(seed)
    entries = geography["growth"]
    growth = Growth(entries, rng, before=30)
    last = place.year(entries[-1]["year"])
    grown = shapely.union_all([place.area(a) for entry in entries for a in entry["areas"]]).difference(zones["rebuilt"])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    out: list[Building] = []
    ended: list[tuple[Building, Event]] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int) -> int:
        start = max(growth.year(at) or last, first - 30)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 30))
        return start

    def lot(shape: shapely.Polygon, at: shapely.Point, start: int, inner: bool, back: bool = False) -> None:
        throw = rng.random()
        for first, end, event in war.spans(at, start, place.NOW, rng):
            last_house = None
            while end - first >= 6:
                until = end if end - first < LASTS[1] or first > TENEMENTS else first + int(rng.integers(*LASTS))
                if throw > OPEN[first > TENEMENTS] * (0.5 if inner else 1):
                    house = _house(shape, first, min(until, end), inner, rng)
                    if back:
                        house.height *= 0.75
                    out.append(house)
                    last_house = house
                first = until
            if event is not None and last_house is not None and last_house.end == event.year:
                ended.append((last_house, event))

    centre = prep(shapely.union_all([zones["north"], zones["south"]]))
    ramparts = prep(zones["ramparts"])
    for block in blocks(features, geography, grown, closed, zones["ramparts"]):
        middle = block.representative_point()
        first = growth.year(middle) or last
        inner = centre.contains(middle)
        size = CROWDED if inner else NEAR if ramparts.contains(middle) else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                lot(shape, at, begins(at, first), inner)
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                if rng.random() < (0.7 if inner else 0.4) and not parks.contains(at):
                    lot(shape, at, begins(at, first) + int(rng.integers(5, 40)), inner, back=True)
                    sheds.append(shape)
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            if garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, begins(garden.representative_point(), first)))
    kept = on_land(out, dry)
    alive = {id(b) for b in kept}
    return kept, yards, [(b, e) for b, e in ended if id(b) in alive]


def _house(shape: shapely.Polygon, start: int, end: int, inner: bool, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 1800:
        # Wooden houses and small manors of the suburbs, and brick houses of two storeys nearer the centre.
        if inner and rng.random() < 0.6:
            return roofed(Building(shape, "biedermeier", rng.uniform(7, 10), start, end, seed=seed), 0.6)
        return roofed(Building(part(shape, rng), "log", rng.uniform(4, 6.5), start, end, seed=seed), 0.75)
    if start < TENEMENTS:
        # Classical houses of brick of two or three storeys, and wooden ones further out.
        if inner or rng.random() < 0.5:
            return roofed(Building(shape, "biedermeier", rng.uniform(9, 14) if inner else rng.uniform(6, 9), start, end, seed=seed), 0.45)
        return roofed(Building(part(shape, rng), "log", rng.uniform(4, 6.5), start, end, seed=seed), 0.7)
    # Tenements of four to six storeys around narrow courts.
    return roofed(Building(shape, "gruenderzeit", rng.uniform(17, 24) if inner else rng.uniform(11, 19), start, end, seed=seed), 0.35)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1400) -> list[Building]:
    """The villages around the town, until the city swallowed them."""
    from atlas.derivations.paris.fabric import _patch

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
    return on_land(laid_out(found, closed, [], _village, turns=TURNS, rng=rng, lot=520, lasts=(60, 140)), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Wooden farmhouses under thatch, gable to the road.
    return roofed(Building(part(shape, rng), "log", rng.uniform(3.4, 5), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.0)
