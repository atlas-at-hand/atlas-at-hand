"""The sea, the lagoons, the rivers and the marshes of Ravenna through time.

The coast moved some eight kilometres to the east in two thousand years, and every river ran elsewhere than today. Today's
water is OpenStreetMap's. The rest is in content/ravenna/geography.yaml:

- `coasts`: the shore in some years. Between two of them it moves in a straight line, and a picture shows the shore in the
  middle of its years.
- `waters`: rivers, canals, harbours and lagoons with their years.
- `marshes`: outlines with the share of their ground under water. Where the pools lay is drawn by rule: the low spots of a
  smooth noise, the same in all ages, so that a pool shrinks where it was. They keep off roads, villages and the dikes of rivers.
"""

from __future__ import annotations

import gc
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes as traced
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations import common
from atlas.derivations.amsterdam import waters as amsterdam
from atlas.derivations.bruges.waters import _lines, _winding
from atlas.derivations.city import ground, place, shores
from atlas.importers.osm import Feature

# The pictures of the water until each of these years. After the last one the map draws today's.
AGES = (-200, -27, 250, 430, 470, 545, 620, 760, 880, 1000, 1100, 1184, 1240, 1300, 1400, 1456, 1500, 1565, 1650, 1700, 1739, 1800,
        1828, 1868, 1910, 1930, 1947, 1959, 1965, 1985)
# The city's story begins here, for the middle of the first picture's years.
FIRST = -500
# Today's water that geography.yaml does not name was dug since this year, for sand, cattle and houses by the water.
PITS = 1960
# A pool smaller than this many square metres is left out, and the metres of a pool's bank that rounding takes off.
POOL, SMOOTH = 5000.0, 14.0
# Pools grow rarer towards the edge of their marsh, over so many metres.
FADE = 900.0
# Dry ground along rivers, and around houses, walls and roads, in metres.
DIKE, YARD = 60.0, 90.0


def _east_of(line: np.ndarray, wiggle: float = 45.0) -> BaseGeometry:
    """The sea east of a shore, whose line bends a little, as a shore of sand and river mouths does."""
    y = np.arange(-place.HALF - 100, place.HALF + 101, 40.0)[::-1]
    x = np.interp(-y, -line[:, 1], line[:, 0])
    x = x + wiggle * (np.sin(y / 760 + 1.1) + 0.5 * np.sin(y / 290 + 0.3) + 0.25 * np.sin(y / 131 + 2.0)) / 1.75
    ends = [(place.HALF + 500, y[-1]), (place.HALF + 500, y[0])]
    return shapely.make_valid(shapely.Polygon([*zip(x, y, strict=True), *ends]))


class Coast:
    """The sea in any year."""

    def __init__(self, geography: dict, today: BaseGeometry):
        self.years = np.array([place.year(e["year"]) for e in geography["coasts"]])
        lines = [np.column_stack(place.to_plane(np.array(e["points"])[:, 1], np.array(e["points"])[:, 0])) for e in geography["coasts"]]
        self.y = np.arange(-place.HALF - 100, place.HALF + 101, 50.0)[::-1]
        self.x = np.array([np.interp(-self.y, -line[:, 1], line[:, 0]) for line in lines])
        self.modern, self.today = geography["coast_of_today"], today

    def line(self, year: float) -> np.ndarray:
        x = [np.interp(year, self.years, column) for column in self.x.T]
        return np.column_stack([x, self.y])

    def sea(self, year: float) -> BaseGeometry:
        if year >= self.modern:
            return self.today
        # The last of the hand-drawn shores stays until the survey of today takes over.
        return shapely.union_all([_east_of(self.line(year)), self.today])


def today(features: list[Feature], inland: list[BaseGeometry], geography: dict, heights: ground.Ground) -> tuple[BaseGeometry, BaseGeometry]:
    """Today's sea, and all of today's water without the ditches."""
    sea = shores.sea(features, [], heights)
    water, _ = amsterdam.today([p for p in (*shapely.get_parts(sea), *inland) if not p.is_empty])
    rivers = [shape for e, shape in _drawn(features, geography["waters"], water) if e["to"] == "now" and "canals" in e]
    return sea, shapely.union_all([water, *rivers]).buffer(1).buffer(-1).simplify(0.4)


def _drawn(features: list[Feature], entries: list[dict], water: BaseGeometry) -> list[tuple[dict, BaseGeometry]]:
    lines, out = _lines(features), []
    for entry in entries:
        if "points" in entry:
            shape = _winding(place.line(entry["points"])).buffer(entry["width"] / 2)
        elif "canals" in entry:
            shape = shapely.union_all([p.buffer(entry["width"] / 2) for p in amsterdam._named(lines, entry)])
        elif "today" in entry:
            shape = water.intersection(place.area(entry["today"]))
        else:
            shape = place.area(amsterdam._natural(entry)["area"])
        out.append((entry, shape))
    return out


def _noise(seed: int = 540) -> np.ndarray:
    """Smooth noise over the square, on the cells of the pictures of the water."""
    rng, cells = np.random.default_rng(seed), ground.COVER_CELLS
    out = np.zeros((cells, cells))
    for metres, weight in ((520, 1.0), (210, 0.55), (90, 0.22)):
        layer = ndimage.gaussian_filter(rng.standard_normal((cells, cells)), metres / (2 * place.HALF / cells))
        out += weight * layer / layer.std()
    return out


def _pools(noise: np.ndarray, area: BaseGeometry, share: float) -> BaseGeometry:
    """The lowest `share` of the ground of an area."""
    if share <= 0:
        return shapely.Polygon()
    x, y = ground.centres(place.HALF, noise.shape[0])
    inside = shapely.contains_xy(area, x.ravel(), y.ravel()).reshape(x.shape)
    step = 2 * place.HALF / noise.shape[0]
    # The edge of the square is no edge of the marsh.
    away = ndimage.distance_transform_edt(np.pad(inside, 1, mode="edge"))[1:-1, 1:-1] * step
    raised = noise + 2.2 * np.clip(1 - away / FADE, 0, 1) ** 2
    wet = inside & (raised < np.quantile(raised[inside], share))
    found = [shapely.geometry.shape(s) for s, _ in traced(wet.astype(np.uint8), wet, transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF))]
    whole = shapely.union_all([p for p in found if p.area > POOL]).simplify(step * 0.8)
    whole = whole.buffer(-SMOOTH).buffer(2 * SMOOTH).buffer(-SMOOTH)
    return shapely.MultiPolygon([p for p in place.polygons(whole) if p.area > POOL])


# What the workers of `waters` share.
_SHARED: dict = {}


def _age(span: tuple[int, int]) -> BaseGeometry:
    since, until = span
    at, middle = until - 1, (since + until) / 2
    coast, drawn, marshes, dry, noise, everything = (_SHARED[k] for k in ("coast", "drawn", "marshes", "dry", "noise", "today"))
    sea = coast.sea(middle)
    alive = [(e, s) for e, s in drawn if place.year(e["from"]) <= at < place.year(e["to"])]
    running = shapely.union_all([s for e, s in alive if not e.get("land")])
    pools = []
    for entry in marshes:
        years, shares = zip(*((place.year(y), s) for y, s in entry["levels"]), strict=True)
        share = float(np.interp(middle, years, shares, left=0.0))
        pools.append(_pools(noise, place.area(entry["area"]), share).difference(sea.buffer(entry["before_coast"])))
    still = shapely.union_all(pools).difference(shapely.union_all([dry, running.buffer(DIKE)]))
    still = shapely.MultiPolygon([p for p in place.polygons(still.buffer(-SMOOTH).buffer(SMOOTH)) if p.area > POOL])
    late = [everything] if at >= PITS else []
    islands = shapely.union_all([s for e, s in alive if e.get("land")])
    return shores.without_specks(shapely.union_all([sea, running, still, *late]).difference(islands)).simplify(0.4)


def waters(features: list[Feature], sea: BaseGeometry, water: BaseGeometry, geography: dict, dry: BaseGeometry) -> tuple[shores.Waters, Coast]:
    """The water of each age. No marsh lies on `dry`, the ground of houses, walls and roads."""
    coast = Coast(geography, sea)
    _SHARED.update(coast=coast, drawn=_drawn(features, geography["waters"], water), marshes=geography["marshes"], dry=dry, noise=_noise(), today=water)
    spans = list(zip((FIRST, *AGES), AGES, strict=False))
    try:
        gc.freeze()
        with ProcessPoolExecutor(min(len(AGES), common.worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            made = list(zip(AGES, pool.map(_age, spans), strict=True))
    finally:
        _SHARED.clear()
    return shores.Waters(water, made), coast


def dry_ground(geography: dict, streets: list[dict]) -> BaseGeometry:
    """Where no marsh lies: the town, the villages and the old roads."""
    villages = [shapely.Point(place.spot(v["at"])).buffer(v["radius"] + YARD) for v in geography["villages"]]
    towns = [place.area(geography["old"]).buffer(YARD), *(place.area(e["area"]).buffer(YARD) for e in geography["early"])]
    roads = [place.line(s["points"]).buffer(YARD / 2) for s in streets]
    return shapely.union_all([*villages, *towns, *roads])
