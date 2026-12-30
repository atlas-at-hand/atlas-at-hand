"""The houses of York before today's.

The places of `early` in content/york/geography.yaml are laid out by rule with the share of their lots built on in each
age: the town outside the fortress, the colonia over the river, the houses of Anglian Eoforwic and the trading place by
Fishergate. From the Vikings on, houses stand along today's streets from the year the town reached a place, since most
streets inside the walls are theirs: digging in Coppergate found the plots of about 900 still in use 700 years later. The
plots are narrow and long, with one house on the street and more behind it. The fires of 1069 and 1137 and the siege of
1644 end the houses in the areas of `fires`, and today's houses end the rest where they take the ground. The size, look
and years of each house are estimates.
"""

from __future__ import annotations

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

WALLED = ("northeast", "micklegate", "walmgate")
# Half the width of the streets that houses line, in metres, inside the walls and outside, and of the lanes and passages between them.
INSIDE = {"primary": 5.5, "secondary": 5, "tertiary": 4.5, "unclassified": 4, "residential": 4, "living_street": 3.5, "pedestrian": 4, "service": 2, "footway": 1.3}
OUTSIDE = {"trunk": 9, "primary": 8, "secondary": 8, "tertiary": 6.5, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5}
# Metres along the street and behind it: a Viking or medieval plot, and a house outside the walls.
PLOT, FAR = (5.8, 11.0), (8.0, 9.0)
# The share of the street front that was yards, gardens and lanes: inside the walls until 1100, until 1700 and later, and outside them.
OPEN, OPEN_OUTSIDE = ((1100, 0.42), (1700, 0.2), (9999, 0.1)), 0.35
# Houses behind the street front: metres along and deep, the yard before them, and the share of plots that have one.
BACK, YARD, BEHIND = (7.0, 6.0), 4.0, 0.5
SMALLEST = 90
# A house lasted about this long before another took its place: those of posts and wattle, and those of oak frames and brick.
WATTLE, FRAMED = (18, 45), (110, 230)
# A Georgian house from before this year gave way to another before ours.
LONG = 1766
# The first year of each way to build.
TIMBER, BRICK, TERRACES = 1180, 1690, 1835
# Vikings, Conquest, fires and siege.
TURNS = (430, 866, 1069)
FARMS = (((80, 160, 300, 420), 70, (14, 26)), ((1150, 1350, 1450, 1700), 110, (12, 20)), ((1650, 1780, 1870, 1960), 170, (14, 26)))


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 306) -> list[Building]:
    """The Roman town outside the fortress and over the river, Eoforwic and its trading place."""
    ground = shapely.union_all([streets(geography, until=880), closed])
    houses = laid_out(quarters(geography["early"], {}), ground, [], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=300, block=2200, lasts=(60, 160))
    return on_land(houses, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 420:
        if quarter.name.startswith("The colonia") and start > 170:
            # Houses and shops of stone and plaster under tiles, some of two storeys.
            return roofed(Building(shape, "insula", rng.uniform(4, 7.5), start, end, seed=seed), 0.42)
        # Strip houses of timber and clay along the roads.
        return roofed(Building(part(shape, rng), "house", rng.uniform(3.2, 4.8), start, end, seed=seed, paved=False), 0.7)
    # Halls and huts of posts, wattle and thatch.
    return roofed(Building(part(shape, rng), "hut", rng.uniform(2.6, 3.8), start, end, seed=seed, paved=False), 1.1)


def street_blocks(features: list[Feature], geography: dict, area: BaseGeometry, closed: BaseGeometry, walled: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets in `area`, without the streets cut later. Inside the walls the lanes and passages count too."""
    later = {entry["street"] for entry in geography["opened"]}
    inside, near = prep(walled), prep(area.buffer(50))
    strips = []
    for f in features:
        kind = f.tags.get("highway", "")
        if f.shape.geom_type != "LineString" or f.tags.get("name") in later or f.tags.get("tunnel") or f.tags.get("bridge") or kind not in INSIDE | OUTSIDE:
            continue
        line = place.plane(f.shape)
        if line.length < 6 or not near.intersects(line):
            continue
        half = INSIDE.get(kind) if inside.contains(line.centroid) else OUTSIDE.get(kind)
        # A passage without a name crosses a yard or a car park of today.
        if half and (kind not in ("service", "footway") or f.tags.get("name")):
            strips.append(line.buffer(half, quad_segs=2))
    return [p for p in place.polygons(area.difference(shapely.union_all([closed, *strips]))) if p.area > SMALLEST]


def _open(start: int, walled: bool) -> float:
    return next(share for until, share in OPEN if start < until) if walled else OPEN_OUTSIDE


def lined(found: list[shapely.Polygon], geography: dict, green: BaseGeometry, dry: Dry, walled: BaseGeometry, seed: int = 866) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses along the streets from the Vikings on, until something later needs their ground, and the gardens behind
    them with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=40)
    fires, parks, inside = Fires(geography["fires"]), prep(green), prep(walled)
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []
    pieces = [(q, inside.contains(p.representative_point())) for p in found for q in (lanes(p, apart=60) if inside.contains(p.representative_point()) else [p]) if q.area > SMALLEST]
    for block, within in pieces:
        middle = growth.year(block.representative_point())
        size = PLOT if within else FAR
        fronts = [shape for shape in rows(block, *size, rng)]
        sheds = [shape for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")) for shape in rows(yard, *BACK, rng) if rng.random() < BEHIND] if within else []
        for shape, back in [*((s, False) for s in fronts), *((s, True) for s in sheds)]:
            at = shape.centroid
            # Outside the walls the houses stop where the drawn outline does, and most gardens beyond it stay open.
            start = growth.year(at) or (middle if within else None)
            if start is None or start > 1860 or parks.contains(at):
                continue
            out += _lot(shape, at, start + (int(rng.integers(5, 60)) if back else 0), fires, within, back, rng)
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            at = garden.representative_point()
            if garden.area > 60 and garden.area < 20_000 and not parks.contains(at) and (start := growth.year(at)):
                yards.append((garden, start))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, walled: bool, back: bool, rng: np.random.Generator) -> list[Building]:
    """One house after another on a plot, until today's buildings replace them."""
    out = []
    throw = rng.random()
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            until = last
            if first < BRICK:
                # Houses of posts and wattle are drawn a few generations at a time, so that the file stays small.
                span = FRAMED if first >= TIMBER else (WATTLE[0] * 3, WATTLE[1] * 3)
                until = min(last, first + int(rng.integers(*span)))
            elif first < LONG:
                until = min(last, first + int(rng.integers(120, 220)))
            if throw > _open(first, walled):
                out.append(_house(shape, first, until, walled, back, rng))
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, walled: bool, back: bool, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    low = 0.75 if back else 1.0
    if start < TIMBER or (not walled and start < 1400):
        # One storey of posts and wattle or oak planks under thatch, end on to the street.
        return roofed(Building(part(shape, rng) if back else shape, "hut", rng.uniform(2.8, 4) * low, start, end, seed=seed, paved=walled), 1.1)
    if start < BRICK:
        # Oak frames filled with laths and plaster, of two and three storeys with jetties, and low cottages outside.
        return roofed(Building(shape if walled else part(shape, rng), "timbered", (rng.uniform(5, 9) if walled else rng.uniform(3.2, 5)) * low, start, end, seed=seed, paved=walled), 0.95)
    if start < TERRACES:
        # Brick under pantiles or slate, of two to four storeys.
        return roofed(Building(shape, "georgian", (rng.uniform(6.5, 11) if walled else rng.uniform(4.6, 8)) * low, start, end, seed=seed), 0.7)
    return roofed(Building(shape, "victorian", (rng.uniform(6.5, 11) if walled else rng.uniform(5, 7)) * low, start, end, seed=seed), 0.7)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1086) -> list[Building]:
    """The villages around the city, until it swallowed them."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        middle, whole = (_patch(x, y, entry["radius"] * share, rng) for share in (0.6, 1.05))
        found += [Quarter(entry["name"], shape, years, shares * share, 420) for share, shape in ((1.0, middle), (0.45, whole.difference(middle)))]
    return on_land(laid_out(found, closed, [], _village, turns=TURNS, rng=rng, lot=420, lasts=(80, 180)), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 1500:
        return roofed(Building(part(shape, rng), "hut", rng.uniform(2.8, 4), start, end, seed=seed, paved=False), 1.1)
    if start < 1720:
        return roofed(Building(part(shape, rng), "timbered", rng.uniform(3.2, 5), start, end, seed=seed, paved=False), 0.95)
    # Brick under pantiles, as the farms of the Vale of York were rebuilt.
    return roofed(Building(part(shape, rng), "georgian", rng.uniform(4.5, 7), start, end, seed=seed, paved=False), 0.8)
