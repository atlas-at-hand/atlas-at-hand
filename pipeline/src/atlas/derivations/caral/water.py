"""The rivers at Caral and the ground that they water.

The Supe and the Pativilca are lines in OpenStreetMap, which are drawn here as wide as the water of the rainy months in the
mountains, December to April. For the rest of the year the Supe is nearly dry. Before the 20th century the bed lay wider and
its banks were uneven, by estimate.

The floor of each valley is found from the model of heights: ground close to the river, little higher than its bed and nearly
level. It is what floods and simple canals could reach. Caral's terrace lies some 25 metres above it and stays desert.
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

# How wide each river's water is today in metres. The one without a name on the map is the Pativilca.
SUPE, WIDTHS = "Río Supe", {"Río Supe": 15.0, None: 55.0}
# Until fields and dykes closed in on the bed, and how much wider it was on each side.
CLOSED, WIDER = 1930, 7.0
# Ground of the valley: at most so far from the river and so high above it in metres, and no steeper in degrees.
FAR, HIGH, STEEP = 1_900.0, 13.0, 7.0


@dataclass
class Waters:
    today: BaseGeometry

    @property
    def years(self) -> list[int]:
        return [CLOSED]

    def before(self, year: int) -> BaseGeometry:
        return rough(self.today.buffer(WIDER), 9, 130).union(self.today) if year <= CLOSED else self.today

    def land_since(self, at: shapely.Point) -> int | None:
        """No land here was won from water."""
        return None


def rivers(features: list[Feature]) -> BaseGeometry:
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    beds = [place.plane(f.shape).buffer(WIDTHS[f.tags.get("name")] / 2) for f in features
            if f.tags.get("waterway") == "river" and f.shape.geom_type == "LineString" and f.tags.get("name") in WIDTHS]
    return shapely.union_all(beds).intersection(window)


def floor(heights: ground.Ground, river: BaseGeometry) -> BaseGeometry:
    """The level ground along the rivers."""
    grid = heights.all
    step = 2 * place.HALF / grid.shape[0]
    x, y = ground.centres(place.HALF, grid.shape[0])
    wet = shapely.contains_xy(river.buffer(step), x.ravel(), y.ravel()).reshape(x.shape)
    away, (row, column) = ndimage.distance_transform_edt(~wet, return_indices=True)
    # The bed's height beside each place, without the noise of the model.
    bed = ndimage.gaussian_filter(np.where(wet, grid, 0), 6) / np.maximum(ndimage.gaussian_filter(wet.astype(float), 6), 1e-6)
    over = grid - bed[row, column]
    slope = np.degrees(np.arctan(np.hypot(*np.gradient(ndimage.gaussian_filter(grid, 1.5), step))))
    level = (away * step < FAR) & (over < HIGH) & (slope < STEEP)
    level = ndimage.binary_closing(ndimage.binary_opening(level, iterations=2), iterations=3)
    found = [shapely.geometry.shape(s) for s, value in shapes(level.astype(np.uint8), transform=Affine(step, 0, -place.HALF, 0, -step, place.HALF)) if value == 1]
    land = shapely.union_all([s.simplify(step) for s in found if s.distance(river) < 60 and s.area > 60_000])
    return shapely.make_valid(land.buffer(15).buffer(-15))
