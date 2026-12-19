"""The houses of Buda, Pest and Óbuda before today's.

Before the 18th century the towns are laid out by rule (city/quarters.py), with the share of their lots that were built
on in each century: the Bronze Age villages, the oppidum on Gellért Hill, Aquincum, and the medieval towns that the
Mongols, the Ottomans and the siege of 1686 emptied. From 1725, when the towns grew again, houses stand along today's
streets from the year the town reached a place, with gaps for yards, until today's houses take their ground. Most streets
of the Inner City and the old suburbs still run where they did in 1800, so that is close, but the houses' sizes and years
are estimates. The great flood of 1838 ended many houses of Pest.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth, courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import lanes, on_land
from atlas.derivations.moscow.waters import Dry
from atlas.importers.osm import Feature

# Half the width of the streets that houses line, in metres.
STREETS = {"trunk": 10, "primary": 9, "secondary": 8, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5, "pedestrian": 5}
# Metres along the street and behind it: a house in the Inner City and on Castle Hill, in the old suburbs, and further out.
CROWDED, NEAR, FAR = (12.0, 12.0), (15.0, 11.0), (18.0, 10.0)
# The share of the street front that was gates, yards and gardens, before the tenements and with them.
OPEN = (0.35, 0.08)
YARD, BACK = 6.0, (10.0, 7.0)
SMALLEST = 250
# A house of the 18th and early 19th centuries lasted about this long before a larger one took its place.
LASTS = (70, 150)
# The Mongols, the fall of Buda and the siege: the towns changed with each.
TURNS = (1241, 1541, 1686)


def quarters(entries: list[dict], areas: dict[str, BaseGeometry]) -> list[Quarter]:
    """The places of `early`, each with its own land. What two of them hold belongs to the first."""
    out, before = [], shapely.Polygon()
    for entry in entries:
        shape = areas[entry["osm"]] if "osm" in entry else place.area(entry["area"])
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        out.append(Quarter(entry["name"], shape.difference(before), years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", 360)))
        before = before.union(shape)
    return out


def early(geography: dict, areas: dict[str, BaseGeometry], closed: BaseGeometry, dry: Dry, seed: int = 89) -> list[Building]:
    """The villages, Aquincum and the towns before 1725."""
    ground = shapely.union_all([streets(geography, until=1800), closed])
    houses = laid_out(quarters(geography["early"], areas), ground, geography["gardens"], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=360, block=2600, lasts=(60, 160))
    return on_land(houses, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 50:
        # Houses of posts and wattle under thatch.
        return roofed(Building(part(shape, rng), "hut", rng.uniform(2.6, 3.8), start, end, seed=seed, paved=False), 1.0)
    if start < 500:
        if quarter.name == "The legionary fortress":
            # Barracks, stores and workshops of stone under tiles, in long rows.
            return roofed(Building(shape, "brick", rng.uniform(5.5, 8), start, end, seed=seed), 0.4)
        return roofed(Building(courtyard(part(shape, rng), 4) if shape.area > 300 else part(shape, rng), "domus", rng.uniform(4, 7), start, end, seed=seed), 0.4)
    if start < 1541:
        # Houses of stone in the walled towns, and of timber and wattle in the open ones.
        walled = quarter.name in ("Buda on Castle Hill", "Pest")
        kind = "medieval" if walled or rng.random() < 0.3 else "house"
        return roofed(Building(part(shape, rng) if not walled else shape, kind, rng.uniform(6, 11) if walled else rng.uniform(3.6, 6.5), start, end, seed=seed, paved=walled), 0.8)
    if start < 1690:
        # Low houses of the Ottoman town around courts.
        return roofed(Building(part(shape, rng), "plastered", rng.uniform(3.6, 6), start, end, seed=seed), 0.35)
    return roofed(Building(part(shape, rng), "biedermeier", rng.uniform(5, 8), start, end, seed=seed), 0.55)


def blocks(features: list[Feature], geography: dict, grown: BaseGeometry, closed: BaseGeometry, zones: dict) -> list[shapely.Polygon]:
    """The land between today's streets inside the town of 1940, without the streets that were cut later."""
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
    old = zones["nagykorut"]
    found = [p for p in place.polygons(grown.difference(ground)) if p.area > SMALLEST]
    return [q for p in found for q in (lanes(p) if old.contains(p.representative_point()) else lanes(p, apart=100)) if q.area > SMALLEST]


def lined(features: list[Feature], geography: dict, growth_entries: list[dict], closed: BaseGeometry, green: BaseGeometry, dry: Dry, zones: dict,
          seed: int = 1725) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the towns from 1725 on, until something later needs their ground, and the gardens inside the
    blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(growth_entries, rng, before=30)
    last = place.year(growth_entries[-1]["year"])
    grown = shapely.union_all([place.area(a) for entry in growth_entries for a in entry["areas"]])
    fires = Fires(geography["fires"])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int) -> int:
        start = max(growth.year(at) or last, first - 30)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 30))
        return start

    for block in blocks(features, geography, grown, closed, zones):
        middle = block.representative_point()
        first = growth.year(middle) or last
        inner = zones["belvaros"].contains(middle) or zones["castle"].contains(middle)
        size = CROWDED if inner else NEAR if zones["nagykorut"].contains(middle) else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                out += _lot(shape, at, begins(at, first), fires, inner, rng)
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                if rng.random() < (0.7 if inner else 0.4) and not parks.contains(at):
                    out += _lot(shape, at, begins(at, first) + int(rng.integers(5, 40)), fires, inner, rng, back=True)
                    sheds.append(shape)
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            if garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, begins(garden.representative_point(), first)))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, inner: bool, rng: np.random.Generator, back: bool = False) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them. One at the
    `back` of a yard is lower."""
    out = []
    throw = rng.random()
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            until = last if last - first < LASTS[1] or first > 1867 else first + int(rng.integers(*LASTS))
            if throw > OPEN[first > 1867] * (0.5 if inner else 1):
                house = _house(shape, first, min(until, last), inner, rng)
                if back:
                    house.height *= 0.75
                out.append(house)
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, inner: bool, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 1800:
        # Baroque houses of one or two storeys under tiled roofs.
        return roofed(Building(shape if inner else part(shape, rng), "biedermeier", rng.uniform(6.5, 11) if inner else rng.uniform(4.5, 7), start, end, seed=seed), 0.55)
    if start < 1867:
        # Classical houses of two or three storeys around courts, after the flood of 1838 mostly of brick.
        return roofed(Building(shape, "biedermeier", rng.uniform(9, 14) if inner else rng.uniform(5, 9), start, end, seed=seed), 0.45)
    # Tenements of four or five storeys around courts with galleries.
    return roofed(Building(shape, "gruenderzeit", rng.uniform(16, 22) if inner else rng.uniform(11, 18), start, end, seed=seed), 0.4)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1730) -> list[Building]:
    """The villages around the towns, until the city swallowed them."""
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
    return on_land(laid_out(found, closed, [], _village, turns=TURNS, rng=rng, lot=520, lasts=(80, 160)), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Long farmhouses, gable to the street, whitewashed under reed or tiles.
    return roofed(Building(part(shape, rng), "house", rng.uniform(3.6, 5.5), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.9)
