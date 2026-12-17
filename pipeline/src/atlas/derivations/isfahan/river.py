"""The Zayandeh Rud at Isfahan, its bed when it ran dry, and the irrigated plain around it.

OpenStreetMap maps the river's bed as water in some stretches and only by its middle line in others, so the bed is the
union of both, with the line widened by hand (content/isfahan/geography.yaml, `river`). The river's banks are held by
the bridges and have hardly moved since the 17th century, so the bed is today's at all dates. What changes is whether
water flows in it: geography.yaml lists the years in which it was dry through most of the year.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller water of today is pools and basins, which the map would draw as specks.
SMALLEST = 5000
NAMES = ("زاینده رود", "زاینده‌رود", "Zayanderud River", "Zayandeh Roud")


def bed(features: list[Feature], geography: dict) -> BaseGeometry:
    """The river's bed: OpenStreetMap's areas of the river, and its middle line as wide as `river.width` says."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    areas, lines = [], []
    for f in features:
        named = f.tags.get("name") in NAMES or f.tags.get("name:en") in NAMES
        if f.tags.get("water") == "river" and f.shape.geom_type.endswith("Polygon"):
            areas.append(shapely.make_valid(place.plane(f.shape)))
        elif f.tags.get("waterway") == "river" and named and f.shape.geom_type == "LineString":
            lines.append(place.plane(f.shape))
    middle = shapely.line_merge(shapely.union_all(lines))
    half = geography["river"]["width"] / 2
    joined = shapely.union_all([*areas, middle.buffer(half, quad_segs=4)]).intersection(window)
    # Only what touches the middle line is the river: the other areas are ponds and pools.
    parts = [p for p in place.polygons(joined.buffer(8).buffer(-8)) if p.distance(middle) < 1]
    return rough(smooth(shapely.union_all(parts)), 3, 90).intersection(window)


def smooth(shape: BaseGeometry, tolerance: float = 15, rounds: int = 4) -> BaseGeometry:
    """The outline with its corners rounded, so that a bend mapped with few points, as at the Si-o-se-pol, is no spike."""
    out = []
    for polygon in place.polygons(shape.simplify(tolerance)):
        rings = [_rounded(np.array(ring.coords), rounds) for ring in (polygon.exterior, *polygon.interiors)]
        out.append(shapely.make_valid(shapely.Polygon(rings[0], rings[1:])))
    return shapely.union_all(out)


def _rounded(ring: np.ndarray, rounds: int) -> np.ndarray:
    """Chaikin's corner cutting: each side keeps its middle half, and the corners between become new sides."""
    for _ in range(rounds):
        a, b = ring[:-1], ring[1:]
        ring = np.empty((len(a) * 2 + 1, 2))
        ring[0:-1:2], ring[1:-1:2] = 0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b
        ring[-1] = ring[0]
    return ring


def channel(river: BaseGeometry, share: float) -> BaseGeometry:
    """The water in a low year: a narrower stream down the middle of the bed."""
    return river.buffer(-share).buffer(share * 0.4)


def waters(geography: dict, river: BaseGeometry, inland: list) -> tuple[Waters, BaseGeometry]:
    """Today's water and the water until each year in which the river ran or stopped, and all other water of today."""
    others = shapely.union_all([p for p in inland if p.area > SMALLEST and not p.intersects(river)])
    entry = geography["river"]
    ages = []
    for age in entry["ages"]:
        parts = [] if age.get("dry") else [river if not age.get("low") else channel(river, age["low"])]
        if age.get("ponds", True):
            parts.append(others)
        ages.append((place.year(age["until"]), shapely.union_all(parts) if parts else shapely.Polygon()))
    flowing = not entry.get("dry_today")
    today = shapely.union_all([river, others]) if flowing else others
    return Waters(today, ages), others


def sunk(surface: ground.Ground, bare: ground.Ground, river: BaseGeometry, depth: float = 2.5) -> ground.Ground:
    """The bare ground with the river's bed below its banks, falling evenly from west to east as the river does."""
    grids = []
    for raw, grid, half in ((surface.all, bare.all, place.HALF), (surface.inner, bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(river, x.ravel(), y.ravel()).reshape(x.shape)
        out = grid.copy()
        if wet.sum() > 10:
            slope, level = np.polyfit(x[wet], raw[wet], 1)
            out[wet] = np.minimum(out[wet], slope * x[wet] + level - depth)
        grids.append(out)
    return ground.Ground(*grids)
