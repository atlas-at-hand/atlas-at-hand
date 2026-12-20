"""The Gulf of Bothnia, the Ume river and its mouth in every age, as the land rose out of the sea.

The coast at Umeå rises by about 8 mm a year against the sea, and rose faster before. Before a year, the sea stood
`RISE` metres higher against today's ground: where the bare ground lay lower than that and the sea could reach it, it
was sea, so the river met the sea further upstream. The heights are Copernicus's surface model with the houses and
trees taken out (city/terrain.py), so an old shore can be wrong where that estimate is, and where people raised the
ground later. Today's river, lakes and the reservoir above Stornorrfors are water in every age; content/umea/geography.yaml
adds land won from the water with the year by which it was land, waters that were dug and waters that are gone.

Stockholm's waters.py does the same for Mälaren; this one has Umeå's shore displacement, and keeps today's inland water
in every age, as the river and its reservoir lie above the sea.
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

# How many metres higher than today the sea stood against the land before each year at Umeå. The last centuries follow
# SMHI's relative land uplift of 8 mm a year at Holmsund; the earlier ones are fitted to SGU's shore displacement model
# (after Påsse and Daniels 2015), by the centuries in which it turns a dozen places of the valley, from Baggböle to the
# airport, from sea into land, at their heights in Copernicus's model. Between two years the level runs straight.
RISE = ((-1000, 32.5), (-500, 26.5), (0, 20.5), (500, 15.0), (800, 11.8), (1000, 9.7), (1200, 7.6), (1300, 6.6), (1400, 5.6),
        (1500, 4.65), (1600, 3.7), (1700, 2.75), (1800, 1.85), (1900, 1.0), (1950, 0.6), (2026, 0.0))
# The years between which the map draws the shore from the heights, each age at the level of its middle year. After 1950
# the change is smaller than the heights can tell.
YEARS = (-1000, -500, 0, 300, 600, 800, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1650, 1700, 1750, 1800, 1850, 1900, 1950)
# Metres of the grid on which the old shores are found.
CELL = 10.0
# Today's water lower than this, in metres, is the sea's: the bays and the river below the town, which rise with it.
LOW = 1.6


def rise(year: float) -> float:
    years, levels = zip(*RISE, strict=True)
    return float(np.interp(year, years, levels))


class Rising:
    """Today's bare ground above the sea, on a grid, to find the shore of any year."""

    def __init__(self, bare: ground.Ground, surface: ground.Ground, water: BaseGeometry, sea: BaseGeometry):
        cells = int(2 * place.HALF / CELL)
        x, y = ground.centres(place.HALF, cells)
        self.transform = Affine(CELL, 0, -place.HALF, 0, -CELL, place.HALF)
        self.above = ndimage.gaussian_filter(bare.at(x.ravel(), y.ravel()).reshape(x.shape), 1.0)
        open_sea = shapely.contains_xy(sea, x.ravel(), y.ravel()).reshape(x.shape)
        wet = shapely.contains_xy(water, x.ravel(), y.ravel()).reshape(x.shape)
        # Water of today that lies as low as the sea and joins it: the river below the town and the bays behind the islands.
        raw = ndimage.median_filter(surface.at(x.ravel(), y.ravel()).reshape(x.shape), size=5)
        low = wet & (raw < LOW)
        labels, _ = ndimage.label(low | open_sea)
        self.wet = np.isin(labels, np.unique(labels[open_sea])) & (low | open_sea)
        self.above[self.wet] = 0.0

    def close(self, dug: BaseGeometry) -> None:
        """Make a dug water's cells land as high as the nearest land beside them, so that the old shores cross it only while the sea stood higher."""
        cells = self.above.shape[0]
        x, y = ground.centres(place.HALF, cells)
        inside = shapely.contains_xy(dug, x.ravel(), y.ravel()).reshape(x.shape)
        if not inside.any():
            return
        self.wet &= ~inside
        grown = ndimage.binary_dilation(inside, iterations=3)
        _, (rows, columns) = ndimage.distance_transform_edt(grown | self.wet, return_indices=True)
        self.above[inside] = self.above[rows, columns][inside]

    def water(self, year: int) -> BaseGeometry:
        """The sea before a year, where it reached from today's."""
        under = (self.above < rise(year)) | self.wet
        labels, _ = ndimage.label(under)
        reached = np.isin(labels, np.unique(labels[self.wet]))
        reached = ndimage.binary_closing(reached, iterations=1) | reached
        shapes = [shapely.geometry.shape(s) for s, v in rasterio.features.shapes(reached.astype(np.uint8), mask=reached, transform=self.transform) if v]
        return shapely.union_all(shapes).simplify(CELL * 0.4)


def waters(geography: dict, features: list[Feature], whole: BaseGeometry, rising: Rising) -> shores.Waters:
    """Today's water, and all water until each year in which something changed."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    known: dict[str, list[BaseGeometry]] = {}
    for f in features:
        if f.shape.geom_type.endswith("Polygon") and (f.tags.get("natural") == "water" or f.tags.get("waterway") == "riverbank"):
            shape = shapely.make_valid(place.plane(f.shape))
            for key in {f.id, f.tags.get("name", "")} - {""}:
                known.setdefault(key, []).append(shape)
    # Land of today that was water until a year: quays and harbours built out into the water.
    won = [(place.year(e["year"]), shapely.union_all([place.area(a) for a in e["areas"]]).difference(whole)) for e in geography["fills"]]
    # Water of today that was land before a year: harbour basins, and the reservoir above the dam.
    dug = [(place.year(e["from"]), _shapes(e, known)) for e in geography["dug"]]
    # Water that is gone, from a year until a year: the rapids below the dam, and bays cut off.
    lost = [(place.year(e["from"]), place.year(e["to"]), _shapes(e, known)) for e in geography["lost"]]
    rising.close(shapely.union_all([s for _, s in dug] or [shapely.Polygon()]))
    years = sorted((set(YEARS[1:]) | {y for y, _ in won} | {y for y, _ in dug} | {y for a, b, _ in lost for y in (a, b)}) - {place.NOW})
    risen = {}
    ages = []
    for until in years:
        year = until - 1
        low = max((y for y in YEARS if y < until), default=None) if until <= YEARS[-1] else None
        if low is not None and low not in risen:
            risen[low] = rising.water((low + min((y for y in YEARS if y > low), default=1975)) / 2)
        shape = shapely.union_all([
            whole.difference(shapely.union_all([s for start, s in dug if start > year] or [shapely.Polygon()])),
            *([risen[low]] if low is not None else []),
            *(s for made, s in won if made > year),
            *(s for start, end, s in lost if start <= year < end),
        ])
        ages.append((until, shores.without_specks(shape.intersection(window))))
    return shores.Waters(whole, [*ages, (place.NOW, whole)])
