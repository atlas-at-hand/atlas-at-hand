"""The Mississippi, Lake Pontchartrain and the canals of New Orleans in every age, and the water of 2005.

Today's water is OpenStreetMap's. Each piece of `fills` in content/new_orleans/geography.yaml was water until its year,
and some only from a year: the shallows filled for the lakefront and the airport, the batture in front of the old levee,
and the Carondelet and New Basin canals with their basins, which are drawn as lines as wide as they were. The waters of
`dug` were dug later. All of these are estimates.

The water of 2005 is the ground below an estimated level in each basin of `floods`, from today's heights. The map draws
all water at the level of the sea, so the flood shows at 0 metres over land that lies lower, as in the first days after
the levees and floodwalls broke. Houses do not wait for it to go, as they do for the lake.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters, without_specks

# Smaller pieces of the flood, in square metres, are hollows that a broken levee did not reach, and so are holes in it.
PUDDLE, ISLAND = 40_000, 20_000


def area(entry: dict) -> BaseGeometry:
    """A fill's land: its area, or its line as wide as the canal was."""
    if "line" in entry:
        return place.line(entry["line"]).buffer(entry["width"] / 2, cap_style="flat")
    return place.area(entry["area"])


def waters(geography: dict, whole: BaseGeometry, later: list[tuple[int, BaseGeometry]]) -> Waters:
    """Today's water, and all water until each year in which a piece of shore or a canal came or went."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    fills = [(place.year(f.get("from", -10_000)), place.year(f["year"]), area(f).difference(whole), "line" in f) for f in geography["fills"]]
    ends = {year for _, year, _, _ in fills} | {first - 1 for first, _, _, _ in fills if first > -10_000} | {first - 1 for first, _ in later}
    ages = []
    for until in sorted(ends):
        gone = [shape for first, shape in later if first > until]
        wide = [shape for first, last, shape, narrow in fills if first <= until <= last and not narrow]
        narrow = [shape for first, last, shape, slim in fills if first <= until <= last and slim]
        # Round the corners of the hand-drawn areas a little, but not the canals, which are narrow.
        drawn = shapely.union_all(wide).buffer(5).buffer(-12).buffer(7) if wide else shapely.Polygon()
        shape = shapely.union_all([whole.difference(shapely.union_all(gone)) if gone else whole, drawn, *narrow])
        ages.append((until, without_specks(shape.intersection(window))))
    ages.append((place.NOW, whole))
    return Waters(whole, ages)


def flood(geography: dict, heights: ground.Ground, whole: BaseGeometry) -> list[tuple[int, BaseGeometry]]:
    """The water of each flood: the ground below its level inside its basin, without the smallest hollows."""
    grid = ndimage.gaussian_filter(heights.all, 1.0)
    cell = 2 * place.HALF / grid.shape[0]
    to_plane = Affine(cell, 0, -place.HALF, 0, -cell, place.HALF)
    out: dict[int, list] = {}
    for entry in geography.get("floods", []):
        low = (grid < entry["level"]).astype(np.uint8)
        found = shapely.union_all([shapely.geometry.shape(s) for s, value in shapes(low, transform=to_plane) if value == 1])
        water = found.intersection(place.area(entry["area"])).difference(whole)
        kept = [shapely.Polygon(p.exterior, [r for r in p.interiors if shapely.Polygon(r).area >= ISLAND]) for p in place.polygons(water) if p.area >= PUDDLE]
        out.setdefault(place.year(entry["year"]), []).extend(kept)
    return [(year, shapely.union_all(parts).buffer(8).buffer(-8)) for year, parts in sorted(out.items())]


def flooded(found: Waters, floods: list[tuple[int, BaseGeometry]]) -> Waters:
    """The same waters with each flood through its year. The map shows an age for the years before its `until`, so the
    flood of 2005 is the age until 2006."""
    ages = list(found.ages)
    for year, water in floods:
        normal = found.before(year)
        ages = [(until, shape) for until, shape in ages if until < year] + [(year, normal), (year + 1, shapely.union_all([normal, water]))] + \
               [(until, shape) for until, shape in ages if until > year + 1]
    return Waters(found.today, ages)


class Won:
    """Tells by which year a place won from the water was land."""

    def __init__(self, geography: dict):
        self.fills = [(place.year(f["year"]), area(f)) for f in geography["fills"]]
        for _, shape in self.fills:
            shapely.prepare(shape)

    def since(self, at: shapely.Point) -> int | None:
        return max((year for year, shape in self.fills if shape.contains(at)), default=None)
