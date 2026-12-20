"""The Baltic, Lake Mälaren, the straits between them and the bays in every age, as the land rose out of the sea.

The land around Stockholm has risen since the ice melted, about 15 metres in the last 3,000 years. Before a year, the
water stood `RISE` metres higher against today's ground: where the bare ground lay lower than that and the water
could reach it, it was water. The heights are Copernicus's surface model with the houses and trees taken out
(city/terrain.py), so the old shores can be wrong where that estimate is, and where people raised the ground later.
content/stockholm/geography.yaml adds what the heights cannot know: land won from the water with the year by which it
was land, waters of today that were dug later, and waters that are gone.
"""

from __future__ import annotations

import numpy as np
import rasterio.features
import shapely
from affine import Affine
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place, shores
from atlas.derivations.st_petersburg.waters import _shapes
from atlas.importers.osm import Feature

# How many metres higher than today the sea and the lake stood against the land before each year (the shore
# displacement of the Stockholm area, after Åse and Ambrosiani, from the sources the content cites). The lake
# follows the sea, as its threshold at Norrström rose with the land. Between two years the level runs straight.
RISE = ((-1000, 14.0), (-500, 11.0), (0, 8.5), (500, 6.5), (800, 5.5), (1000, 4.8), (1100, 4.3), (1200, 3.6), (1300, 3.0),
        (1400, 2.6), (1500, 2.2), (1600, 1.8), (1700, 1.4), (1800, 1.0), (1850, 0.8), (1900, 0.5), (2000, 0.1), (2026, 0.0))
# The years between which the map draws the shore from the heights, each age at the level of its first year. After 1850
# the rise is smaller than the heights can tell.
YEARS = (-1000, -500, 0, 300, 600, 800, 1000, 1100, 1200, 1250, 1300, 1400, 1500, 1600, 1700, 1800, 1850)
# Metres of the grid on which the old shores are found.
CELL = 10.0
# Waters of today on lower ground than this, in metres, are the sea's or the lake's, and rise with them.
LOW = 1.6


def rise(year: float, rises: tuple = RISE) -> float:
    years, levels = zip(*rises, strict=True)
    return float(np.interp(year, years, levels))


class Rising:
    """Today's ground above the sea or the lake beside it, on a grid, to find the shore of any year. `rises` is the shore
    displacement, Stockholm's unless a town elsewhere gives its own."""

    def __init__(self, bare: ground.Ground, surface: ground.Ground, water: BaseGeometry, rises: tuple = RISE):
        self.rises = rises
        cells = int(2 * place.HALF / CELL)
        x, y = ground.centres(place.HALF, cells)
        self.transform = Affine(CELL, 0, -place.HALF, 0, -CELL, place.HALF)
        flat = bare.at(x.ravel(), y.ravel()).reshape(x.shape)
        wet = shapely.contains_xy(water, x.ravel(), y.ravel()).reshape(x.shape)
        # The level of each water: its surface in the model, as most of its cells give it.
        raw = surface.at(x.ravel(), y.ravel()).reshape(x.shape)
        labels, count = ndimage.label(wet)
        levels = np.asarray(ndimage.median(raw, labels, np.arange(1, count + 1)))
        sea = np.zeros(count + 1, bool)
        sea[1:] = levels < LOW
        self.wet = sea[labels]
        level = np.where(self.wet, np.concatenate([[0.0], levels])[labels], np.nan)
        # Every place takes the level of the nearest water that rises with the sea.
        _, (rows, columns) = ndimage.distance_transform_edt(~self.wet, return_indices=True)
        self.above = ndimage.gaussian_filter(np.where(self.wet, 0.0, flat - level[rows, columns]), 1.0)

    def close(self, dug: BaseGeometry) -> None:
        """Make a dug water's cells land as high as the nearest land beside them, so that the old shores cross it only while the water stood higher."""
        cells = self.above.shape[0]
        x, y = ground.centres(place.HALF, cells)
        inside = shapely.contains_xy(dug, x.ravel(), y.ravel()).reshape(x.shape)
        if not inside.any():
            return
        self.wet &= ~inside
        # Each cell takes the height of the nearest land a few cells from the canal, beyond the smoothing of its banks.
        grown = ndimage.binary_dilation(inside, iterations=3)
        _, (rows, columns) = ndimage.distance_transform_edt(grown | self.wet, return_indices=True)
        self.above[inside] = self.above[rows, columns][inside]

    def water(self, year: int) -> BaseGeometry:
        """The water of the sea and the lake before a year, where it reached from today's."""
        under = (self.above < rise(year, self.rises)) | self.wet
        labels, _ = ndimage.label(under)
        reached = np.isin(labels, np.unique(labels[self.wet]))
        # Close gaps of a cell on the grid rather than with buffers, which are slow on shores this long.
        reached = ndimage.binary_closing(reached, iterations=1) | reached
        shapes = [shapely.geometry.shape(s) for s, v in rasterio.features.shapes(reached.astype(np.uint8), mask=reached, transform=self.transform) if v]
        return shapely.union_all(shapes).simplify(CELL * 0.4)


def waters(geography: dict, features: list[Feature], whole: BaseGeometry, rising: Rising, levels: tuple = YEARS) -> shores.Waters:
    """Today's water, and all water until each year in which something changed. `levels` are the years between which the
    shore is drawn from the heights, Stockholm's unless a town gives its own."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    known: dict[str, list[BaseGeometry]] = {}
    for f in features:
        if f.shape.geom_type.endswith("Polygon") and (f.tags.get("natural") == "water" or f.tags.get("waterway") == "riverbank"):
            shape = shapely.make_valid(place.plane(f.shape))
            for key in {f.id, f.tags.get("name", "")} - {""}:
                known.setdefault(key, []).append(shape)
    # Land of today that was water until a year: quays and fills built out into the water.
    won = [(place.year(e["year"]), shapely.union_all([place.area(a) for a in e["areas"]]).difference(whole)) for e in geography["fills"]]
    # Water of today that was land before a year: canals and the cut through Hammarby.
    dug = [(place.year(e["from"]), _shapes(e, known)) for e in geography["dug"]]
    # Water that is gone, from a year until a year: lakes filled in and bays cut off.
    lost = [(place.year(e["from"]), place.year(e["to"]), _shapes(e, known)) for e in geography["lost"]]
    rising.close(shapely.union_all([s for _, s in dug] or [shapely.Polygon()]))
    years = sorted((set(levels[1:]) | {y for y, _ in won} | {y for y, _ in dug} | {y for a, b, _ in lost for y in (a, b)}) - {place.NOW})
    risen = {}
    ages = []
    for until in years:
        year = until - 1
        # The level of the age's first year, as the water fell through it.
        low = max((y for y in levels if y < until), default=None) if until <= levels[-1] else None
        if low is not None and low not in risen:
            risen[low] = rising.water(low)
        # Before 1850 the water of the age's level holds today's water too, less what was dug later, on the grid.
        base = risen[low] if low is not None else whole.difference(shapely.union_all([s for start, s in dug if start > year] or [shapely.Polygon()]))
        shape = shapely.union_all([
            base,
            *(s for start, s in dug if low is not None and start <= year),
            *(s for made, s in won if made > year),
            *(s for start, end, s in lost if start <= year < end),
        ])
        ages.append((until, shores.without_specks(shape.intersection(window))))
    return shores.Waters(whole, [*ages, (place.NOW, whole)])
