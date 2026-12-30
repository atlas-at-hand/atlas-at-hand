"""The houses of Washington, Georgetown and Alexandria before today's, of which nobody knows each, so they are estimates.

Most streets of L'Enfant's plan and of the two older towns still run where they did, so the houses before today's stand
in rows along today's streets, from the year the town reached a place (`growth` in content/washington/geography.yaml),
as London's do (london/fabric.py), and lots near the town's edge waited longer for a house, so it thinned out into the
fields and along the roads out of it (`ribbons`). Each stands until a building of today takes its ground. Where a whole quarter was
cleared, as Southwest in the 1950s, streets by rule take the place of the lost ones (`lost`). Houses in the corridors
burned in 1968 end then. The villages and the towns of the Nacotchtank are laid out by rule (city/quarters.py).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import outlines
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.kyoto.noise import field, warped
from atlas.derivations.london import fabric as london
from atlas.derivations.paris.fabric import until
from atlas.importers.osm import Feature

# Metres along the street and behind it: of a house in the old towns and the middle, and of one farther out.
NEAR, FAR = (7.0, 11.0), (14.0, 10.0)
# An old house that a building of today replaced within so many years was hardly there: the street was first built up
# with today's houses, and it is left out.
SHORT = 25
# Houses of wood came first in the new city, and brick ones took their place.
TIMBER = (35, 80)
# Years on average, after the town reached a place, before a block began to fill and before a lot in it was built on, so
# that houses stand far apart near the edge of the town. No lot waits longer than LATEST.
BLOCK, FILL, LATEST = 8.0, 22.0, 1930
# Alexandria and Georgetown sold their lots at auction when they were laid out, and the first outlines of the federal
# city of 1800 are drawn tight around its first houses, so these filled within a few years, unlike the rest of the
# federal city, where lots stood empty for decades: the years a lot waited there on average, and how many metres around
# the colonial towns they reached. Beyond that nobody built before the federal city's lots were sold, from CITY.
COLONIAL, CITY = (10.0, 1500.0), 1792
# Along the roads out of town: the years a lot waited on average, and the share of lots built on at all.
ROADSIDE = (30.0, 0.55)
# How many of a house's nearest houses, within how many metres, must stand before the ground around it is paved.
DENSE = (10, 16, 45.0)
# Metres from a road out of town that its houses stand within, how far the outlines' edges are warped, and how far
# outside the first outline and how many years before it the first houses came.
ROAD, WARP, LEAD = 45.0, 180.0, (50.0, 20)


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, standing: list[Building], seed: int = 1800) -> list[Building]:
    """The houses along today's streets of the towns before today's, until a building of today takes their ground."""
    rng = np.random.default_rng(seed)
    reach = Reach(geography["growth"], geography["ribbons"])
    last = place.year(geography["growth"][-1]["year"])
    lost = shapely.union_all([place.area(a) for a in geography["lost"]["areas"]])
    parks = prep(green.difference(lost))
    cleared = [(place.year(c["year"]), prep(place.area(c["area"]))) for c in geography["cleared"]]
    lots, owns, sizes = [], [], []
    for block in london.blocks_today(features, reach.with_roads(geography), closed):
        middle = block.representative_point()
        first = reach.years(np.array([middle.coords[0]]))[0][0]
        if np.isnan(first):
            first = last
        away = float(np.hypot(middle.x, middle.y))
        own = rng.exponential(BLOCK)
        for shape in london.rows(block, *(NEAR if first < 1830 or away < 3500 else FAR), rng):
            if not parks.contains(shape.centroid):
                lots.append(shape)
                owns.append(own)
                sizes.append(away)
    at = np.array([lot.centroid.coords[0] for lot in lots]).reshape(-1, 2)
    reached, roadside = reach.years(at)
    colonial = shapely.contains_xy(reach.steps[0][1].buffer(COLONIAL[1]), at[:, 0], at[:, 1])
    first = shapely.contains_xy(reach.steps[1][1], at[:, 0], at[:, 1])
    out: list[Building] = []
    for i in np.flatnonzero(~np.isnan(reached)):
        if roadside[i] and rng.random() > ROADSIDE[1]:
            continue
        if roadside[i]:
            delay = rng.exponential(ROADSIDE[0])
        elif first[i]:
            delay = rng.exponential(COLONIAL[0])
        else:
            delay = owns[i] + rng.exponential(FILL)
        start = int(min(max(reached[i] + delay, -np.inf if colonial[i] else CITY), LATEST))
        point = shapely.Point(at[i])
        end = next((year for year, area in cleared if area.contains(point)), place.NOW)
        out += _lot(lots[i], start, end, sizes[i], rng)
    old = until(out, standing, [])
    return [b for b in old if b.end - b.start >= SHORT or b.end < place.NOW and b.end - b.start >= 8 and b.kind == "wooden"]


class Reach:
    """When the town reached a place, between the outline before that leaves it out and the first that holds it.

    A place just inside the earlier outline was reached soon after it, and one at the edge of the later outline only by
    then or a little after. The edges are warped by a few hundred metres and the years by a smooth field, so the town
    grows out in uneven tongues and not in the outlines' straight lines. Along the roads out of town (`ribbons`), houses
    came earlier and stood farther apart, from the year at the road's start to the year at its end. A town of narrow
    outlines can ask for a smaller `warp` than the WARP metres of Washington's.
    """

    def __init__(self, growth: list[dict], ribbons: list[dict], warp: float = WARP):
        self.steps = outlines(growth)
        self.warp = warp
        self.ribbons = [(place.line(r["points"]), place.year(r["from"]), place.year(r["to"])) for r in ribbons]

    def with_roads(self, geography: dict) -> dict:
        """The geography with the land beside the ribbons added to the town, so that their blocks are cut too."""
        areas = []
        for line, *_ in self.ribbons:
            for p in place.polygons(line.buffer(ROAD + 30)):
                lon, lat = place.to_globe(*np.array(p.exterior.coords).T)
                areas.append([[float(b), float(a)] for a, b in zip(lon, lat, strict=True)])
        return dict(geography, growth=[*geography["growth"], {"year": geography["growth"][-1]["year"], "areas": areas}])

    def years(self, at: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The year each point was reached, or NaN, and whether it was reached first by a road."""
        x, y = at[:, 0], at[:, 1]
        wx, wy = warped(x, y, self.warp, 900, 1791)
        lag = field(x, y, 700, 1792)
        out = np.full(len(at), np.nan)
        before, earlier = self.steps[0][0] - LEAD[1], None
        for year, shape in self.steps:
            # The colonial towns of the first outline were laid out at once and are drawn tight around them, so they are
            # neither warped nor lagged.
            sx, sy = (x, y) if earlier is None else (wx, wy)
            inside = np.isnan(out) & shapely.contains_xy(shape, sx, sy)
            points = shapely.points(sx[inside], sy[inside])
            to_edge = shapely.distance(shape.boundary, points)
            from_earlier = shapely.distance(earlier, points) if earlier is not None else np.full(len(points), LEAD[0])
            span = year - before
            late = from_earlier / np.maximum(from_earlier + to_edge, 1.0)
            out[inside] = np.clip(before + span * (late + (0.5 if earlier is not None else 0.0) * lag[inside]), before, year + span * 0.4)
            before, earlier = year, shape
        roadside = np.zeros(len(at), bool)
        for line, start, end in self.ribbons:
            near = shapely.distance(line, shapely.points(x, y)) < ROAD
            along = shapely.line_locate_point(line, shapely.points(x[near], y[near])) / line.length
            year = start + (end - start) * along + 6 * lag[near]
            first = np.isnan(out[near]) | (year < out[near])
            roadside[np.flatnonzero(near)[first]] = True
            out[np.flatnonzero(near)[first]] = year[first]
        return out, roadside


def _lot(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator) -> list[Building]:
    """A house of wood first where the town is young, then one of brick that stands until it is replaced."""
    out = []
    if start < 1840 and rng.random() < 0.55:
        lasts = int(rng.integers(*TIMBER))
        out.append(_house(shape, start, min(start + lasts, end), away, rng, "wooden"))
        start += lasts
    if end - start >= 4:
        out.append(_house(shape, start, end, away, rng, "georgian" if start < 1850 else "victorian"))
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator, kind: str) -> Building:
    if kind == "wooden":
        height, pitch = rng.uniform(5.5, 8), 0.7
    elif kind == "georgian":
        height, pitch = rng.uniform(7.5, 11) if away < 4000 else rng.uniform(6, 9), 0.6
    else:
        height, pitch = rng.uniform(9, 13) if away < 4000 else rng.uniform(7.5, 10), 0.0
    building = Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000)))
    return roofed(building, pitch) if pitch else building


def paving(houses: list[Building], dense: tuple[int, int, float] = DENSE) -> list[Building]:
    """The houses as the paved ground sees them: each from when most lots around it had a house.

    Streets and yards were paved where the town was built up, while the ground between scattered houses stayed grass.
    A house counts from the year that dense[0] of its dense[1] nearest houses within dense[2] metres stood.
    """
    paved = [b for b in houses if b.paved]
    middles = np.array([b.shape.centroid.coords[0] for b in paved])
    starts = np.array([b.start for b in paved], float)
    away, near = cKDTree(middles).query(middles, k=dense[1])
    since = np.sort(np.where(away <= dense[2], starts[near], np.inf), axis=1)[:, dense[0] - 1]
    return [replace(b, start=int(max(b.start, year))) for b, year in zip(paved, since, strict=True) if np.isfinite(year) and year < b.end]


def burned(old: list[Building], geography: dict, seed: int = 1968) -> list[Building]:
    """Houses in the corridors burned in April 1968 end then, where they stood until later."""
    rng = np.random.default_rng(seed)
    for entry in geography["burned"]:
        area, year = prep(place.area(entry["area"])), place.year(entry["year"])
        for b in old:
            if b.start < year < b.end and area.contains(b.shape.centroid) and rng.random() < entry.get("share", 0.6):
                b.end = year
    return [b for b in old if b.end - b.start >= 4]


def towns(geography: dict, closed: BaseGeometry, seed: int = 1608) -> list[Building]:
    """The villages of the Nacotchtank and the hamlets and villages around the city, laid out by rule."""
    found = []
    for entry in geography["villages"]:
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        shares = np.array([share for _, share in entry["levels"]], float)
        shape = place.area(entry["area"]) if "area" in entry else shapely.Point(place.spot(entry["at"])).buffer(entry["radius"], 16)
        found.append(Quarter(entry["name"], shape, years, shares, entry.get("lot", 600)))
    kinds = {entry["name"]: entry.get("kind", "village") for entry in geography["villages"]}
    return laid_out(found, closed, [], lambda q, shape, start, end, rng: _village(kinds[q.name], shape, start, end, rng),
                    turns=(), rng=np.random.default_rng(seed), lot=600, lasts=(25, 60))


def _village(kind: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if kind == "native":
        # A house of bent saplings under bark or mats, longer than wide.
        x, y = shape.centroid.coords[0]
        house = place.rectangle(x, y, rng.uniform(4, 6), rng.uniform(7, 14), rng.uniform(0, 180))
        return roofed(Building(shapely.geometry.polygon.orient(house), "hut", rng.uniform(2.6, 3.4), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.2)
    part = london.part(shape, rng)
    kind = "wooden" if start < 1850 or rng.random() < 0.6 else "semi"
    return roofed(Building(part, kind, rng.uniform(5, 8), start, end, seed=int(rng.integers(1, 32000))), 0.7)
