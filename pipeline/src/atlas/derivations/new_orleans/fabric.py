"""The houses of New Orleans before today's: the camps before the town, the town along today's streets, the villages and
the plantations.

The camps at the ends of the portage are laid out by rule (city/quarters.py), with the share of their lots built on in
each age. From 1718 houses stand along today's streets from the year the town reached a place, until today's houses take
their ground. Until the drainage of the 1910s the town reaches only ground above the height that each date of `growth`
gives, so that it spreads along the natural levee of the river and the ridges and stops at the back swamp (Reach).
Their looks follow the city's history: French houses of boards and of brick between posts under steep roofs, the
plastered Creole townhouses and cottages under tiles that the Spanish rules asked for after the fires of 1788 and 1794,
brick rows in the American sector, villas in the Garden District and rows of shotgun houses in the faubourgs. Sugar and
cotton plantations line the river, with a big house near the levee and the cabins of the enslaved behind it, until the
town reaches them. The heights and years of each house are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from scipy import ndimage
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.budapest.fabric import quarters
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import Quarter, laid_out, streets
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.moscow.fabric import lanes, on_land
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.paris.fabric import _patch
from atlas.importers.osm import Feature

# Half the width of the streets that houses line, in metres.
STREETS = {"trunk": 12, "primary": 10, "secondary": 8, "tertiary": 7, "unclassified": 5.5, "residential": 5.5, "living_street": 4.5, "pedestrian": 5}
SMALLEST = 150
# Metres along the street and behind it: a house of the old town and the American sector, a Creole cottage or a shotgun
# of the faubourgs, a villa of the Garden District, and one further out.
CROWDED, NEAR, GARDEN, FAR = (9.0, 14.0), (8.0, 17.0), (22.0, 30.0), (10.0, 18.0)
# The share of the street front that was yards, gates and empty lots.
OPEN = 0.12
# A house before 1830 lasted about this long before a larger one took its place.
LASTS = (50, 110)
# Blocks the town reached later are left to today's houses, which take their years from the growth.
LINED_UNTIL = 1905
CROWDED_ZONES = ("quarter", "cbd")
NEAR_ZONES = ("marigny", "treme", "bywater", "lowergarden", "algiers")
TURNS = (1718, 1788, 1803)
# A place in the Mississippi, before Jackson Square.
RIVER = (29.9550, -90.0580)


class Reach:
    """When the town reached a place: some time between the last outline that leaves it out and the first that holds
    it. An outline with `above` holds only ground above that height."""

    def __init__(self, entries: list[dict], heights: ground.Ground, rng: np.random.Generator, before: int = 20):
        grid = ndimage.gaussian_filter(heights.all, 1.0)
        whole: BaseGeometry = shapely.Polygon()
        self.shapes: list[tuple[int, BaseGeometry]] = []
        for entry in entries:
            whole = shapely.union_all([whole, *(place.area(points) for points in entry["areas"])])
            shape = whole.intersection(above(grid, entry["above"])) if "above" in entry else whole
            self.shapes.append((place.year(entry["year"]), shape.buffer(0)))
        self.steps = [(year, prep(shape)) for year, shape in self.shapes]
        self.rng, self.before = rng, before

    def year(self, at: shapely.Point) -> int | None:
        last = self.steps[0][0] - self.before
        for year, shape in self.steps:
            if shape.contains(at):
                return int(self.rng.integers(last, year))
            last = year
        return None

    def by(self, year: int) -> BaseGeometry:
        """The ground the town held by a year."""
        return next((shape for until, shape in reversed(self.shapes) if until <= year), shapely.Polygon())


def above(grid: np.ndarray, height: float) -> BaseGeometry:
    """Where a grid of the whole ground lies above a height, as areas on the plane."""
    cell = 2 * place.HALF / grid.shape[0]
    high = (grid > height).astype(np.uint8)
    found = [shapely.geometry.shape(s) for s, value in shapes(high, transform=Affine(cell, 0, -place.HALF, 0, -cell, place.HALF)) if value == 1]
    return shapely.union_all(found).buffer(cell * 0.6).buffer(-cell * 0.6)


def early(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 1699) -> list[Building]:
    """The camps at the ends of the portage."""
    ground_ = shapely.union_all([streets(geography, until=1718), closed])
    houses = laid_out(quarters(geography["early"], {}), ground_, [], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=420, block=2400, lasts=(30, 90))
    return on_land(houses, dry)


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Round and long houses of posts, cane and palmetto thatch, and shelters of bark.
    return roofed(Building(part(shape, rng), "hut", rng.uniform(2.6, 4), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.0)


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


def lined(found: list[shapely.Polygon], geography: dict, growth: Reach, green: BaseGeometry, dry: Dry, zones: dict,
          seed: int = 1721) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from 1718 to 1905, until something later needs their ground, and the yards behind them with
    the year they began. Each street block the town reached by `LINED_UNTIL` is built on whole, from the year it reached the block's middle;
    in the old town and the American sector each lot has its own year."""
    rng = np.random.default_rng(seed)
    fires = Fires(geography["fires"])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    prepared = {name: prep(shape) for name, shape in zones.items()}
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def where(at: shapely.Point) -> str:
        return next((name for name in (*CROWDED_ZONES, *NEAR_ZONES, "garden") if prepared[name].contains(at)), "out")

    def begins(at: shapely.Point, first: int | None) -> int:
        start = first + int(rng.integers(0, 15))
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    for whole in found:
        middle = whole.representative_point()
        reached = growth.year(middle)
        if reached is None:
            continue
        if reached > LINED_UNTIL:
            # Only the yards, behind today's houses.
            yards += [(garden, reached + int(rng.integers(0, 15))) for garden in place.polygons(whole.buffer(-(FAR[1] + 2), join_style="mitre"))
                      if garden.area > 60 and not parks.contains(garden.representative_point())]
            continue
        zone = where(middle)
        crowded = zone in CROWDED_ZONES
        size = CROWDED if crowded else NEAR if zone in NEAR_ZONES else GARDEN if zone == "garden" else FAR
        for block in (lanes(whole, apart=120) if whole.area > 30_000 else [whole]):
            for shape in rows(block, *size, rng):
                at = shape.centroid
                if rng.random() < OPEN or parks.contains(at):
                    continue
                # In the old town and the American sector the outlines are drawn lot by lot.
                own = growth.year(at) if crowded else reached
                if own is None:
                    continue
                out += _lot(shape, at, begins(at, own), fires, zone, rng)
            behind = block.buffer(-(size[1] + 2), join_style="mitre")
            for garden in place.polygons(behind):
                if garden.area > 60 and not parks.contains(garden.representative_point()):
                    yards.append((garden, begins(garden.representative_point(), reached)))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, zone: str, rng: np.random.Generator) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them."""
    out = []
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            until = last if first > 1830 or last - first < LASTS[1] else first + int(rng.integers(*LASTS))
            out.append(_house(shape, first, min(until, last), zone, rng))
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, zone: str, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    crowded = zone in CROWDED_ZONES
    if start < 1788:
        # French and early Spanish houses: boards or brick between posts, raised a little, under steep hipped roofs of
        # shingles or bark, many with a gallery.
        kind = "timbered" if rng.random() < 0.45 else "wooden"
        return roofed(Building(part(shape, rng), kind, rng.uniform(4, 6.5), start, end, seed=seed), 1.0)
    if zone == "quarter":
        if start < 1850:
            # Plastered townhouses of two and three storeys with balconies, and Creole cottages, after the Spanish rules
            # of 1795 asked for brick and tiles.
            tall = rng.uniform(8, 13) if rng.random() < 0.6 else rng.uniform(5, 7)
            return roofed(Building(shape, "venetian", tall, start, end, seed=seed), 0.5 if rng.random() < 0.7 else 0.0)
        return roofed(Building(shape, "venetian" if rng.random() < 0.6 else "georgian", rng.uniform(9, 14), start, end, seed=seed), 0.4 if rng.random() < 0.5 else 0.0)
    if zone == "cbd":
        if start < 1880:
            # Rows of red brick townhouses and stores of three and four storeys, as the Americans built them.
            return roofed(Building(shape, "georgian" if rng.random() < 0.6 else "redbrick", rng.uniform(10, 15), start, end, seed=seed), 0.3 if rng.random() < 0.4 else 0.0)
        return Building(shape, "victorian" if rng.random() < 0.5 else "redbrick", rng.uniform(12, 20), start, end, seed=seed)
    if zone == "garden":
        # Villas of the Americans in their gardens, of two storeys with galleries.
        return roofed(Building(part(shape, rng), "villa", rng.uniform(8, 11), start, end, seed=seed), 0.6)
    if start < 1860 and (crowded or zone in NEAR_ZONES):
        # Creole cottages, plastered or of boards, of one storey and a half under a steep roof.
        return roofed(Building(part(shape, rng), "pastel", rng.uniform(5, 7), start, end, seed=seed), 0.9)
    # Shotgun houses of boards painted in many colours, one room wide, singles and doubles, with a camelback now and then.
    return roofed(Building(part(shape, rng), "painted", rng.uniform(4.5, 6.5) if rng.random() < 0.85 else rng.uniform(7, 8.5), start, end, seed=seed), 0.7)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1730) -> list[Building]:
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
    return on_land(laid_out(found, closed, [], _village, turns=TURNS, rng=rng, lot=420, lasts=(50, 120)), dry)


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 1800:
        return roofed(Building(part(shape, rng), "wooden", rng.uniform(4, 5.5), start, end, seed=seed, paved=False), 1.0)
    return roofed(Building(part(shape, rng), "pastel" if start < 1860 else "painted", rng.uniform(4.5, 7), start, end, seed=seed, paved=False), 0.8)


def plantations(first: BaseGeometry, heights: ground.Ground, town: BaseGeometry, growth: Reach, dry: Dry, seed: int = 1750) -> list[Building]:
    """The plantations along the river: a big house near the levee and the cabins of the enslaved in rows behind it,
    every 450 metres or so along both banks where the ground is high, until the town reaches them."""
    rng = np.random.default_rng(seed)
    middle = shapely.Point(place.spot(RIVER))
    river = next(p for p in place.polygons(first) if p.contains(middle))
    keep = prep(town.buffer(200))
    out = []
    for ring in [river.exterior, *river.interiors]:
        line = shapely.LineString(ring.coords)
        for at in np.arange(rng.uniform(0, 450), line.length, 450.0):
            p, q = line.interpolate(at), line.interpolate(min(at + 5, line.length))
            dx, dy = (q.x - p.x) / 5, (q.y - p.y) / 5
            for side in (-1, 1):
                # The land lies to one side of the bank; the big house stands about 150 metres from it.
                x, y = p.x - dy * 150 * side, p.y + dx * 150 * side
                spot = shapely.Point(x, y)
                if max(abs(x), abs(y)) > place.HALF * 0.95 or first.contains(spot) or keep.contains(spot) or heights.at(x, y)[0] < 0.3:
                    continue
                start = int(rng.integers(1722, 1790)) if np.hypot(x, y) < 8000 else int(rng.integers(1740, 1810))
                end = int(rng.integers(1860, 1900))
                turn = float(np.degrees(np.arctan2(dx, dy)))
                house = place.rectangle(x, y, rng.uniform(16, 22), rng.uniform(14, 18), turn)
                out.append(roofed(Building(shapely.geometry.polygon.orient(house), "farm", rng.uniform(7, 9), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.6))
                # Two rows of cabins, 120 to 250 metres further from the river.
                for row in (0, 1):
                    back = 150 + 120 + row * 40
                    for k in range(int(rng.integers(5, 10))):
                        along = (k - 4) * 18
                        cx, cy = p.x - dy * back * side + dx * along, p.y + dx * back * side + dy * along
                        if first.contains(shapely.Point(cx, cy)):
                            continue
                        cabin = place.rectangle(cx, cy, rng.uniform(6, 8), rng.uniform(5, 6), turn)
                        out.append(roofed(Building(shapely.geometry.polygon.orient(cabin), "wooden", rng.uniform(3, 3.8), start + int(rng.integers(0, 15)), end,
                                                   seed=int(rng.integers(1, 32000)), paved=False), 0.8))
    return on_land(out, dry)
