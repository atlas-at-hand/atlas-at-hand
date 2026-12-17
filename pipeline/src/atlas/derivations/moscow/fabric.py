"""The houses of Moscow before today's: wooden houses in yards along today's streets, from the year the town reached a place.

Most streets inside the Garden Ring still run where they did before 1812, so the houses before today's stand along
them here, with gaps for yards and gardens. That is an assumption, and so are the houses' sizes and years. The great
fires end what stood in their areas. Before the 14th century, and in the villages, city/quarters.py lays out lots.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out, quarters, streets
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.waters import Dry
from atlas.importers.osm import Feature

# Half the width of the streets that houses line, in metres.
STREETS = {"trunk": 10, "primary": 9, "secondary": 8, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5, "pedestrian": 5}
# Metres along the street and behind it: a house in Kitai-gorod and the White City, in the rest of the old town, and
# in the suburbs where yards were wider.
CROWDED, NEAR, FAR = (11.0, 10.0), (13.0, 10.0), (17.0, 9.0)
# The share of the street front that was fences and gates, before the fire of 1812 and after it, and how much of
# that the crowded middle had.
OPEN, MIDDLE = (0.4, 0.2), 0.6
SMALLEST = 250
# A wooden house lasted about this long, if no fire took it first.
LOG_LASTS = (50, 110)
STONE_LASTS = (120, 260)
# The Mongols, the Time of Troubles and the fire of 1812: houses changed with each.
TURNS = (1238, 1612, 1812)


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 1147) -> list[Building]:
    """The hillforts, the first town on the hill and its suburb, until the town of the 14th century took their place."""
    ground = shapely.union_all([streets(geography, until=1400), closed])
    houses = laid_out(quarters(geography["early"], lot=300), ground, [], _early, turns=TURNS[:1], rng=np.random.default_rng(seed), lot=300, block=2600, lasts=(30, 90))
    return on_land(houses, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if start < 900:
        # Round and square huts, half sunk in the ground, in the hillforts.
        return roofed(Building(part(shape, rng), "hut", rng.uniform(2.4, 3.6), start, end, seed=int(rng.integers(1, 32000))), 1.0)
    return roofed(Building(part(shape, rng), "log", rng.uniform(3.2, 5.5), start, end, seed=int(rng.integers(1, 32000))), 1.0)


def on_land(houses: list[Building], dry: Dry) -> list[Building]:
    """Nobody builds in a pond or a moat, so a house there waits until its ground is land."""
    out = []
    for b in houses:
        if since := dry.since(b.shape.centroid):
            b.start = max(b.start, since + b.seed % 12)
        if b.end - b.start >= 6:
            out.append(b)
    return out


def blocks(features: list[Feature], geography: dict, closed: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets inside the town of 1914, without the streets that were cut later."""
    later = {entry["street"] for entry in geography["opened"]}
    grown = shapely.union_all([place.area(a) for entry in geography["growth"] for a in entry["areas"]])
    strips = []
    for f in features:
        half = STREETS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("name") in later or f.tags.get("tunnel") or f.tags.get("bridge"):
            continue
        line = place.plane(f.shape)
        if line.length > 6:
            strips.append(line.buffer(half, quad_segs=2))
    # A place of `early` that lasts past 1500, such as the Kremlin, keeps its own houses.
    own = [place.area(q["area"]) for q in geography["early"] if place.year(q["levels"][-1][0]) > 1500]
    ground = shapely.union_all([streets(geography, until=1900), closed, *strips, *own])
    inner = prep(place.area(geography["old"]))
    found = [p for p in place.polygons(grown.difference(ground)) if p.area > SMALLEST]
    return [q for p in found for q in (lanes(p) if inner.contains(p.representative_point()) else [p]) if q.area > SMALLEST]


def lanes(block: shapely.Polygon, apart: float = 75, half: float = 2.5) -> list[shapely.Polygon]:
    """In the old town, a large block of today, such as a park on a cleared quarter, was crossed by lanes that are
    gone. They run along its sides this far apart, so that houses also stand inside it."""
    if block.area < apart * apart * 3:
        return [block]
    c0, c1, c2 = np.array(block.minimum_rotated_rectangle.exterior.coords)[:3]
    cuts = []
    for along, across in ((c1 - c0, c2 - c1), (c2 - c1, c1 - c0)):
        length = float(np.hypot(*across))
        for t in np.arange(apart, length - apart / 2, apart):
            at = c0 + across / length * t
            cuts.append(shapely.LineString([at - along * 0.1, at + along * 1.1]))
    return place.polygons(block.difference(shapely.union_all(cuts).buffer(half, quad_segs=1)))


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry, seed: int = 1812) -> list[Building]:
    """The houses of the town from the 14th century on, until something later needs their ground."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=40)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    stone = prep(shapely.union_all([place.area(a) for a in geography["stone"]]))
    parks = prep(green)
    out: list[Building] = []
    for block in blocks(features, geography, closed):
        middle = block.representative_point()
        first = growth.year(middle) or last
        away = float(np.hypot(middle.x, middle.y))
        size = CROWDED if away < 1600 else NEAR if away < 2600 else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if parks.contains(at):
                continue
            reached = growth.year(at) or last
            start = max(reached, first - 30)
            for opened, gone, garden in gardens:
                if opened < start + 60 and gone > start and garden.contains(at):
                    start = gone + int(rng.integers(0, 30))
            out += _lot(shape, at, start, fires, stone.contains(at), away, rng)
    return on_land(out, dry)


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, stony: bool, away: float, rng: np.random.Generator) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them."""
    out = []
    throw = rng.random()
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            stone = first > 1813 or (stony and first > 1680 and rng.random() < 0.5)
            lasts = STONE_LASTS if stone else LOG_LASTS
            until = last if last - first < lasts[1] or first > 1870 else first + int(rng.integers(*lasts))
            # Where yards and fences were, no house stands.
            if throw > OPEN[first > 1812] * (MIDDLE if away < 1600 else 1):
                out.append(_house(shape, first, min(until, last), away, stony, rng))
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, stony: bool, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    centre = away < 2400
    if start < 1700 or (start < 1813 and not (stony or centre and rng.random() < 0.3)):
        # Log houses, of one or two storeys, under steep roofs of planks.
        return roofed(Building(part(shape, rng), "log", rng.uniform(4, 7.5) if start > 1500 else rng.uniform(3.4, 6), start, end, seed=seed), 0.9)
    if start < 1870:
        # Plastered houses of one or two storeys with a mezzanine, many of them of wood.
        height = rng.uniform(6.5, 11) if centre or stony else rng.uniform(5, 8)
        return roofed(Building(shape, "pastel", height, start, end, seed=seed), 0.4)
    # Houses of flats for rent, of three to six storeys, along the streets of the old town.
    height = rng.uniform(12, 21) if centre else rng.uniform(8, 14)
    return roofed(Building(shape, "pastel" if rng.random() < 0.4 else "umbertine", height, start, end, seed=seed), 0.3)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1300) -> list[Building]:
    """The villages and the monks' and craftsmen's settlements around the town, until the city swallowed them."""
    from atlas.derivations.paris.fabric import _patch

    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        # A dense middle along the street, and a looser edge.
        middle, whole = (_patch(x, y, r * share, rng) for share in (0.6, 1.05))
        for share, shape in ((1.0, middle), (0.5, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, 520))
    return on_land(laid_out(found, closed, [], _village, turns=TURNS, rng=rng, lot=520, lasts=LOG_LASTS), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "log" if start < 1830 or rng.random() < 0.7 else "pastel"
    return roofed(Building(part(shape, rng), kind, rng.uniform(3.4, 6.5), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.9)
