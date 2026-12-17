"""The houses of Prague before today's.

IPR Praha maps the land that was built on in 1840, and dates today's buildings by the oldest map that shows them. A
building that shows on the stable cadastre of 1842 stands on its plot from the year its town reached the place, first
as a medieval house and from the Baroque on as it is now. The rest of the land of 1840 is cut into lots by rule, each
with a house from the year its town reached it until a later house takes its ground. When a town reached a place, and
how full it was in each century, comes from the towns in content/prague/geography.yaml; their levels are estimates.

Before the towns, the hamlets of the Slavs, the hillforts and the settlements below the castle are laid out by rule
(city/quarters.py). Houses built after 1842 that are gone stand where a later house of today stands among older ones.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import FLAT, Building, clean, mansard, roofed
from atlas.derivations.city.lots import courtyard, halves
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.prague.modern import SURVEYED, House

# The Baroque rebuilt the old towns: a house of 1842 has looked as it does now since a year in this span.
BAROQUE = (1650, 1800)
# The Thirty Years' War and the Hussite wars, which no wooden house outlived for long.
TURNS = (1420, 1620)
# A medieval house before the Baroque lasted this long before another stood on its plot.
LASTS = (90, 220)
# The last year that the houses laid out on the land of 1840 can stand, before paris.fabric.until ends them.
STANDING = 2026
# Houses of 1843 to 1918 that are gone stand where a later house stands among houses of those years.
LATER = 1918


class Towns:
    """The towns and villages of the geography, each with the share of its land that was built on in each year."""

    def __init__(self, geography: dict, areas: dict[str, BaseGeometry]):
        """`areas` are OpenStreetMap's areas by id, on the plane, for towns that take their bounds from a cadastral area."""
        self.quarters = [Quarter(t["name"], (areas[t["osm"]] if "osm" in t else place.area(t["area"])).buffer(0),
                                 np.array([place.year(y) for y, _ in t["levels"]]), np.array([s for _, s in t["levels"]], float), t.get("lot", 260))
                         for t in geography["towns"]]
        self.prepared = [prep(q.area) for q in self.quarters]
        self.village = Quarter("village", shapely.Polygon(), *(np.array(v, float) for v in zip(*geography["village"], strict=True)), 420)

    def of(self, at: shapely.Point) -> Quarter:
        """The first town that holds a place, else a village."""
        return next((q for q, shape in zip(self.quarters, self.prepared, strict=True) if shape.contains(at)), self.village)

    def reached(self, at: shapely.Point, rng: np.random.Generator) -> int:
        """When a place that was built on in 1842 was first built on: the first year in which more of its town was built
        on than the place's own rank."""
        quarter, rank = self.of(at), rng.uniform(0.02, 0.98)
        every = np.arange(quarter.years[0], SURVEYED + 1)
        share = np.interp(every, quarter.years, quarter.shares) / max(quarter.shares.max(), 1e-6)
        return int(every[np.argmax(share >= rank)]) if (share >= rank).any() else int(rng.integers(1700, SURVEYED))


def kept(found: list[House], towns: Towns, closed: BaseGeometry, seed: int = 1842) -> list[Building]:
    """Today's houses of 1842 before they took their present look: their year becomes that of the Baroque rebuilding,
    and medieval houses stand on their plots from when the town reached them until then."""
    rng = np.random.default_rng(seed)
    shut = prep(closed)
    out = []
    for house in found:
        if not house.old:
            continue
        at = shapely.Point(house.x, house.y)
        first = towns.reached(at, rng)
        rebuilt = int(rng.integers(max(first + 20, BAROQUE[0]), BAROQUE[1])) if first < BAROQUE[1] - 30 else int(rng.integers(min(first + 5, SURVEYED), SURVEYED + 1))
        house.start = rebuilt
        if shut.contains(at) or rebuilt - first < 12:
            continue
        outline = clean(house.shape, 0.6)
        if outline is None or outline.area < 20:
            continue
        storeys = 3 if house.height > 12 else 2
        while rebuilt - first >= 12:
            end = rebuilt if rebuilt - first < LASTS[1] else first + int(rng.integers(*LASTS))
            for turn in TURNS:
                if first < turn - 20 < end and rng.random() < 0.6:
                    end = turn + int(rng.integers(-2, 12))
            out.append(_old(outline, first, min(end, rebuilt), storeys, rng))
            first = min(end, rebuilt)
    return out


def _old(shape: shapely.Polygon, start: int, end: int, storeys: int, rng: np.random.Generator) -> Building:
    """A house of the old towns: of wood and clay before 1230, then of stone with a steep tiled roof."""
    seed = int(rng.integers(1, 32000))
    if start < 1230:
        return roofed(Building(_part(shape, rng, 0.5), "timbered", rng.uniform(3.5, 5.5), start, end, seed=seed), 1.0)
    height = storeys * rng.uniform(3.0, 3.6) + (0 if start < 1400 else 1.5)
    building = roofed(Building(shape, "medieval", height, start, end, seed=seed), 1.1)
    return mansard(building, 2.5, 4.0) if building.roof == FLAT else building


def lots(blocks: BaseGeometry, standing: list[House], towns: Towns, closed: BaseGeometry, seed: int = 1840) -> list[Building]:
    """Houses on the built-up land of 1840 where no house of 1842 stands today, laid out by rule in each town."""
    taken = shapely.union_all([h.shape.buffer(2.5) for h in standing if h.old])
    free = blocks.difference(taken).difference(closed)
    found = []
    for quarter in [*towns.quarters, towns.village]:
        shape = free.intersection(quarter.area) if not quarter.area.is_empty else free.difference(shapely.union_all([q.area for q in towns.quarters]))
        # The levels end with the survey, but its houses stand on until later ones take their ground (paris.fabric.until).
        # Up to the present, not place.NOW: every year more is one more generation of houses to lay out.
        found.append(Quarter(quarter.name, shape, np.append(quarter.years, STANDING), np.append(quarter.shares, quarter.shares[-1]), quarter.lot))
    return laid_out(found, shapely.Polygon(), [], _lot, turns=TURNS, rng=np.random.default_rng(seed), lot=260, block=2400, lasts=LASTS)


def _lot(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    village = quarter.name == "village"
    if start < 1230:
        return roofed(Building(_part(shape, rng, 0.4), "timbered" if rng.random() < 0.6 else "hut", rng.uniform(3, 5), start, end, seed=seed, paved=False), 1.0)
    if village:
        kind = "farm" if shape.area > 500 and rng.random() < 0.4 else "plastered"
        building = Building(courtyard(shape, 6) if kind == "farm" else _part(shape, rng, 0.45), kind, rng.uniform(3.5, 6), start, end, seed=seed, paved=False)
        return roofed(building, 0.9)
    if start < BAROQUE[0]:
        height = rng.uniform(6, 9) if start < 1400 else rng.uniform(7, 11)
        building = roofed(Building(_part(shape, rng, 0.8), "medieval", height, start, end, seed=seed), 1.1)
    else:
        height = rng.uniform(9, 14)
        building = roofed(Building(_part(shape, rng, 0.85), "biedermeier", height, start, end, seed=seed), 0.8)
    return mansard(building, 2.5, 4.0) if building.roof == FLAT else building


def early(geography: dict, closed: BaseGeometry, seed: int = 880) -> list[Building]:
    """The hamlets, hillforts and early towns laid out by rule, before the towns of 1842."""
    found = []
    for entry in geography["early"]:
        shape = place.area(entry["area"]) if "area" in entry else shapely.Point(place.spot(entry["at"])).buffer(entry["radius"], 12)
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        found.append(Quarter(entry["name"], shape, years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", 520)))
    return laid_out(found, closed, [], _early, turns=(1257, 1348, 1420), rng=np.random.default_rng(seed), lot=520, lasts=(60, 160))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if start < 1100:
        # Houses sunk into the ground, with a low roof of thatch or boards, and yards of trodden earth between them.
        return roofed(Building(_part(shape, rng, 0.22), "hut", rng.uniform(2.4, 3.4), start, end, seed=seed, paved=False), 0.8)
    if start < 1230 and rng.random() < 0.7:
        return roofed(Building(_part(shape, rng, 0.35), "timbered", rng.uniform(3.5, 5), start, end, seed=seed, paved=False), 1.0)
    # The stone houses of the Romanesque town, of which about seventy survive in cellars.
    return roofed(Building(_part(shape, rng, 0.4), "medieval", rng.uniform(5, 7.5), start, end, seed=seed), 1.0)


def _part(shape: shapely.Polygon, rng: np.random.Generator, share: float) -> shapely.Polygon:
    """The house on a lot, with a yard or a garden beside it."""
    pieces = list(halves(shape, shape.area * share, 0.0, rng))
    return shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape


def lost(found: list[House], growth: dict[int, BaseGeometry] | None = None, seed: int = 1890) -> list[Building]:
    """The houses of 1843 to 1918 that stood where a later one stands: among houses of those years, or on land that IPR
    Praha's maps of 1880 and 1920 show built on."""
    rng = np.random.default_rng(seed)
    spots = np.array([[h.x, h.y] for h in found])
    starts = np.array([h.start for h in found])
    heights = np.array([h.height for h in found])
    old = np.flatnonzero((starts <= LATER) & (starts > SURVEYED))
    tree = cKDTree(spots[old])
    later = np.flatnonzero(starts > LATER)
    around = cKDTree(spots).query_ball_point(spots[later], 110, return_length=True)
    mine = tree.query_ball_point(spots[later], 110, return_length=True)
    among = (around >= 6) & (mine >= 0.45 * around)
    # The first map of IPR Praha that shows a place built on, after the land of 1840.
    mapped = np.zeros(len(found), int)
    for year in sorted(y for y in (growth or {}) if SURVEYED < y <= 1920)[::-1]:
        mapped[shapely.contains_xy(growth[year], *spots.T)] = year
    if growth:
        mapped[shapely.contains_xy(growth[1840], *spots.T)] = 0
    out = []
    near = tree.query_ball_point(spots[later], 110)
    for i, close, together in zip(later.tolist(), near, among.tolist(), strict=True):
        house = found[i]
        if together:
            first = int(np.median(starts[old][close])) + int(rng.integers(-6, 7))
            top = float(np.median(heights[old][close]) or 14) + float(rng.uniform(-1.5, 1.5))
            if house.tags.get("building") in ("house", "detached", "villa", "garage", "industrial", "warehouse"):
                continue
        elif mapped[i]:
            # Built on between the map before and this one: Karlín, Smíchov, Holešovice and the other suburbs.
            first = int(mapped[i]) - int(rng.integers(0, 35 if mapped[i] == 1880 else 40))
            top = float(rng.uniform(11, 17))
        else:
            continue
        last = house.start
        if last - first < 12:
            continue
        for part in place.polygons(house.shape):
            outline = clean(part, 0.5)
            if outline is None or outline.area <= 40:
                continue
            seed_ = int(rng.integers(1, 32000))
            if not together and outline.area > 1500:
                # A large outline on the suburbs' land was mostly a works or a store.
                out.append(roofed(Building(outline, "hall", float(rng.uniform(8, 12)), first, last, seed=seed_), 0.4))
            else:
                out.append(roofed(Building(outline, "gruenderzeit", max(top, 9), first, last, seed=seed_), 0.75))
    return out
