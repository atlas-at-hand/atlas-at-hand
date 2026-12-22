"""The Mississippi, its old bends, Cahokia Creek and the ponds of Cahokia in every age, and two floods.

Today's water is OpenStreetMap's. Each piece of `fills` in content/cahokia/geography.yaml was water until its year, and
some only from a year: an area, a line as wide as a creek was, or the ground of an area that lies `below` a height, such
as the borrow pits and the low land around Horseshoe Lake, which the ground still shows. The waters of `dug` came later.
All of these are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters, without_specks
from atlas.derivations.new_orleans.fabric import above

# Smaller pieces of low ground, in square metres, are ditches and hollows, and smaller islands in it are left out too.
PUDDLE, ISLAND = 2_500, 6_000


def course(points: np.ndarray, swing: float, seed: int = 7) -> np.ndarray:
    """A creek through some drawn points, with bends of up to `swing` metres between them, since nobody mapped its own."""
    line = shapely.LineString(points)
    count = max(2, round(line.length / 260))
    at = shapely.get_coordinates(shapely.line_interpolate_point(line, np.linspace(0, 1, count + 1), normalized=True))
    along = np.gradient(at, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.random.default_rng(seed).uniform(0.4, 1, count + 1) * np.where(np.arange(count + 1) % 2, 1, -1) * swing
    side[[0, -1]] = 0
    at += np.column_stack([-along[:, 1], along[:, 0]]) * side[:, None]
    for _ in range(3):
        a, b = at[:-1], at[1:]
        at = np.vstack([at[:1], np.stack([a * 0.75 + b * 0.25, a * 0.25 + b * 0.75], axis=1).reshape(-1, 2), at[-1:]])
    return at


def shape_of(entry: dict, grid: np.ndarray) -> BaseGeometry:
    """The land of one fill."""
    if "line" in entry:
        line = place.line(entry["line"])
        return (shapely.LineString(course(shapely.get_coordinates(line), entry["swing"])) if "swing" in entry else line).buffer(entry["width"] / 2)
    whole = place.area(entry["area"])
    if "below" not in entry:
        return whole
    low = whole.difference(above(grid, entry["below"])).buffer(-8).buffer(12)
    kept = [shapely.Polygon(p.exterior, [r for r in p.interiors if shapely.Polygon(r).area >= ISLAND]) for p in place.polygons(low) if p.area >= PUDDLE]
    return shapely.union_all(kept).buffer(4).buffer(-4)


def waters(geography: dict, whole: BaseGeometry, later: list[tuple[int, BaseGeometry]], heights: ground.Ground) -> Waters:
    """Today's water, and all water until each year in which a piece of it came or went."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    grid = ndimage.gaussian_filter(heights.all, 0.8)
    fills = [(place.year(f.get("from", -10_000)), place.year(f["year"]), shape_of(f, grid).difference(whole)) for f in geography["fills"]]
    ends = {year for _, year, _ in fills} | {first - 1 for first, _, _ in fills if first > -10_000} | {first - 1 for first, _ in later}
    ages = []
    for until in sorted(ends):
        gone = [shape for first, shape in later if first > until]
        there = [shape for first, last, shape in fills if first <= until <= last]
        now = whole.difference(shapely.union_all(gone)) if gone else whole
        ages.append((until, without_specks(shapely.union_all([now, *there]).intersection(window))))
    return Waters(whole, ages)
