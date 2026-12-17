"""The houses of St Petersburg before today's, and of Nyen and the villages before the city.

Most streets of the old city still run where they were laid out in the 18th century, so the houses before today's
stand along them, from the year the town reached a place until today's building takes their ground. That is an
assumption, and so are the houses' sizes and years. Where `stone` was required early, the houses are plastered
brick; elsewhere they are of logs until the 19th century. Fires, the flood of 1824 and the firewood of the siege end
some of them. Nyen, the villages and the suburbs that are gone are laid out by rule (city/quarters.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import STREETS, lanes
from atlas.derivations.st_petersburg.waters import Dry
from atlas.importers.osm import Feature

# Metres along the street and behind it: a house in the centre, in the rest of the town, and in the suburbs.
CROWDED, NEAR, FAR = (16.0, 13.0), (15.0, 11.0), (17.0, 9.0)
# Within these distances of the Admiralty.
CENTRE, TOWN = 2600, 4200
# The share of the street front that was fences, gates and empty lots, in the 18th century and after it.
OPEN = (0.35, 0.15)
# Behind the houses on the street, a yard this deep, then sheds, stables and wings along its edge, and a garden in the rest.
YARD, BACK = 7.0, (11.0, 8.0)
BACK_FILL = ((CENTRE, 0.8), (TOWN, 0.55), (np.inf, 0.35))
SMALLEST = 250
LOG_LASTS = (45, 100)
STONE_LASTS = (110, 220)
# Most houses that stood in these years were changed in them: the plan after the fires, and the end of wooden building in the centre.
TURNS = (1737, 1830)
# The share of wooden houses outside the centre that the people of the besieged city took apart for firewood.
FIREWOOD = 0.6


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
    ground = shapely.union_all([closed, *strips])
    found = [p for p in place.polygons(grown.difference(ground)) if p.area > SMALLEST]
    return [q for p in found for q in lanes(p, apart=90 if np.hypot(*p.representative_point().coords[0]) < TOWN else 110) if q.area > SMALLEST]


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1703) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from 1703 on, until something later needs their ground, and the gardens inside the
    blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=12)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    stone = [(place.year(s["from"]), prep(place.area(s["area"]))) for s in geography["stone"]]
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int) -> int:
        start = max(growth.year(at) or last, first - 20)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    def stony(at: shapely.Point) -> int:
        """From when houses here were of brick and plaster."""
        return min((year for year, area in stone if area.contains(at)), default=1870)

    for block in blocks(features, geography, closed):
        middle = block.representative_point()
        first = growth.year(middle) or last
        away = float(np.hypot(middle.x, middle.y))
        size = CROWDED if away < CENTRE else NEAR if away < TOWN else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                out += _lot(shape, at, begins(at, first), fires, stony(at), away, rng)
        fill = next(share for reach, share in BACK_FILL if away < reach)
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                if rng.random() < fill and not parks.contains(at):
                    out += _lot(shape, at, begins(at, first) + int(rng.integers(5, 40)), fires, stony(at), away, rng, back=True)
                    sheds.append(shape)
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            if garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, begins(garden.representative_point(), first)))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, stone_from: int, away: float, rng: np.random.Generator,
         back: bool = False) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them. One at
    the `back` of a yard is lower."""
    out = []
    throw = rng.random()
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            stone = first >= stone_from or (first > 1714 and away < CENTRE and rng.random() < 0.25)
            lasts = STONE_LASTS if stone else LOG_LASTS
            until = last if last - first < lasts[1] or first > 1870 else first + int(rng.integers(*lasts))
            for turn in TURNS:
                if not stone and first < turn - 10 < until and away < TOWN and rng.random() < 0.6:
                    until = turn + int(rng.integers(0, 25))
            if throw > OPEN[first > 1800]:
                house = _house(shape, first, min(until, last), away, stone, rng)
                if back:
                    house.height *= 0.7
                out.append(house)
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, stone: bool, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if not stone:
        # Log houses of one storey, or two in the town, under roofs of planks or iron.
        return roofed(Building(part(shape, rng), "log", rng.uniform(4, 7.5) if away < TOWN else rng.uniform(3.6, 6), start, end, seed=seed), 0.8)
    if start < 1840:
        # Plastered houses of brick, of two or three storeys, in the colours of the time.
        height = rng.uniform(8, 13) if away < CENTRE else rng.uniform(6, 10)
        return roofed(Building(shape, "pastel", height, start, end, seed=seed), 0.4)
    # Blocks of flats for rent of four to six storeys.
    height = rng.uniform(15, 22) if away < TOWN else rng.uniform(10, 16)
    return roofed(Building(shape, "gruenderzeit", height, start, end, seed=seed), 0.25)


def on_land(houses: list[Building], dry: Dry) -> list[Building]:
    """Nobody builds in the river or the sea, so a house there waits until its ground is land."""
    out = []
    for b in houses:
        if since := dry.since(b.shape.centroid):
            b.start = max(b.start, since + b.seed % 12)
        if b.end - b.start >= 6:
            out.append(b)
    return out


def firewood(houses: list[Building], centre: BaseGeometry, seed: int = 1942) -> None:
    """In the winter of 1941 and 1942 wooden houses outside the centre were taken apart to burn."""
    rng = np.random.default_rng(seed)
    inside = prep(centre)
    for b in houses:
        if b.kind == "log" and b.start < 1941 < b.end and not inside.contains(b.shape.centroid) and rng.random() < FIREWOOD:
            b.end = 1942


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1500) -> list[Building]:
    """The Finnish and Ingrian villages, the manors along the Neva, and the suburbs that the city swallowed."""
    from atlas.derivations.paris.fabric import _patch

    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        middle, whole = (_patch(x, y, r * share, rng) for share in (0.55, 1.05))
        for share, shape in ((1.0, middle), (0.45, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, entry.get("lot", 700)))
    return on_land(laid_out(found, closed, [], _village, turns=(1703, 1830), rng=rng, lot=700, lasts=LOG_LASTS), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return roofed(Building(part(shape, rng), "log", rng.uniform(3.4, 6), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.9)


def towns(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 1632) -> list[Building]:
    """Nyen and the other places with lots along their streets, from `early` in the geography."""
    houses = laid_out(quarters(geography["early"], lot=420), closed, [], _town, turns=(1656, 1703), rng=np.random.default_rng(seed), lot=420, block=2600, lasts=LOG_LASTS)
    return on_land(houses, dry)


def _town(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return roofed(Building(part(shape, rng), "log", rng.uniform(4, 7), start, end, seed=int(rng.integers(1, 32000))), 0.9)
