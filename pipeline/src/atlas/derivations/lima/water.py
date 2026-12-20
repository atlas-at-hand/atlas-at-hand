"""The sea and the Rímac at Lima in every age, and the land that the canals of the valley watered.

Today's coast and river are OpenStreetMap's. content/lima/geography.yaml has the land won from the sea: the port of
Callao and the beaches at the foot of the cliffs of the Costa Verde, each with the year by which it was land. Before
its banks were walled in the 20th century the Rímac ran in a wider bed of stones, whose width is an estimate.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.importers.osm import Feature

# Until its banks were walled, and how much wider its bed of stones was on each side, in metres.
WALLED, WIDER = 1930, 14.0


def river(features: list[Feature]) -> BaseGeometry:
    """The Rímac as OpenStreetMap draws its bed."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    beds = [shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("water") == "river" and f.shape.geom_type.endswith("Polygon")]
    return shapely.union_all(beds).intersection(window).buffer(3).buffer(-3)


@dataclass
class Waters:
    """The sea and the river: today's, and all water until each year in which land was won or the river walled."""

    sea: BaseGeometry
    rimac: BaseGeometry
    fills: list[tuple[int, BaseGeometry]]

    @property
    def today(self) -> BaseGeometry:
        return shapely.union_all([self.sea, self.rimac])

    @property
    def years(self) -> list[int]:
        return sorted({made for made, _ in self.fills} | {WALLED})

    def before(self, year: int) -> BaseGeometry:
        won = [shape for made, shape in self.fills if made >= year]
        sea = shapely.union_all([self.sea, *won]).buffer(5).buffer(-12).buffer(7) if won else self.sea
        bed = self.wild if year <= WALLED else self.rimac
        return shapely.union_all([sea, bed])

    @property
    def wild(self) -> BaseGeometry:
        """The Rímac's bed before its walls: wider and with uneven banks."""
        return rough(self.rimac.buffer(WIDER), 6, 120).union(self.rimac)

    def land_since(self, at: shapely.Point) -> int | None:
        return max((made for made, shape in self.fills if shape.contains(at)), default=None)


def waters(sea: BaseGeometry, rimac: BaseGeometry, entries: list[dict]) -> Waters:
    """`band` keeps only the land within that many metres of today's sea, such as a beach below a cliff."""
    fills = []
    for entry in entries:
        shape = place.area(entry["area"])
        if band := entry.get("band"):
            shape = shape.intersection(sea.buffer(band))
        shape = shape.difference(sea)
        shapely.prepare(shape)
        fills.append((place.year(entry["year"]), shape))
    return Waters(sea, rimac, fills)


def sea_level(heights: ground.Ground, sea: BaseGeometry, shore: float = 1.0) -> ground.Ground:
    """The sea at 0 and the land at least `shore` above it."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        wet = shapely.contains_xy(sea, x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, 0.0, np.maximum(grid, shore)))
    return ground.Ground(*grids)


def irrigated(heights: ground.Ground, area: BaseGeometry, water: BaseGeometry, highest: float, steepest: float) -> BaseGeometry:
    """The land inside `area` that the canals could reach: lower than `highest` metres and less steep than `steepest` degrees."""
    step = 2 * place.HALF / heights.all.shape[0]
    grid = heights.all
    slope = np.degrees(np.arctan(np.hypot(*np.gradient(grid, step))))
    flat = ndimage.binary_opening((grid < highest) & (slope < steepest), iterations=2)
    found = [shapely.geometry.shape(s) for s, value in shapes(flat.astype(np.uint8), transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF)) if value == 1]
    land = shapely.union_all([s.simplify(step) for s in found if s.area > 60_000])
    return land.buffer(0).intersection(area).difference(water)
