"""The plain of Huế, which villages turned into wet rice. The hills south of the river kept their woods and scrub."""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place

# Rice grows below this height in metres, where the ground falls less than STEEP metres in a metre.
HIGHEST, STEEP = 9.0, 0.04
# The side in metres of the squares that the plain is made of.
CELL = 52.0


def plain(heights: ground.Ground, water: BaseGeometry, highest: float = HIGHEST) -> BaseGeometry:
    """The low and level ground outside the water, as squares joined together."""
    count = int(2 * place.HALF / CELL)
    x, y = ground.centres(place.HALF, count)
    level = ndimage.gaussian_filter(heights.at(x.ravel(), y.ravel()).reshape(x.shape), 1.0)
    across, along = np.gradient(level, CELL)
    low = (level < highest) & (np.hypot(across, along) < STEEP) & ~shapely.contains_xy(water, x.ravel(), y.ravel()).reshape(x.shape)
    low = ndimage.binary_opening(low, iterations=1)
    half = CELL / 2 + 0.5
    return shapely.union_all(shapely.box(x[low] - half, y[low] - half, x[low] + half, y[low] + half))
