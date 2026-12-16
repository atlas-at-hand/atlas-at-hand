"""The bare ground around a city, estimated from a model of its surface.

Copernicus measured the tops of roofs and trees. In a dense city every cell is too high, by about half the height of its
houses. Streets and yards between them lie lower, so the ground is taken from the lowest cells around each place.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.merge import merge
from scipy import ndimage

from atlas.derivations import city
from atlas.derivations.city import ground, place
from atlas.derivations.city.place import HALF, INNER
from atlas.fetch import raw_path
from atlas.importers import copernicus_dem

# The hills are wider than this and houses narrower, in metres.
WIDE = 150
# The share of the cells around a place that are taken to be ground.
LOW_SHARE = 18
# Land lies at least this far above the sea.
SHORE = 1.0


def rasters(data_dir: Path, source_id: str) -> Iterator[ground.Raster]:
    """One raster of the tiles around the city, as it can lie where four of them meet."""
    lon, lat = place.to_globe([-HALF, HALF], [-HALF, HALF])
    window = shapely.box(lon[0], lat[0], lon[1], lat[1]).buffer(city.MARGIN)
    tiles = [rasterio.open(raw_path(data_dir, file.sha256)) for file in city.lock(source_id).files]
    tiles = [tile for tile in tiles if shapely.box(*tile.bounds).intersects(window)]
    data, transform = merge(tiles)
    for tile in tiles:
        tile.close()
    yield ground.Raster(data[0].astype(float), transform, copernicus_dem.CRS, 30)


def bare(surface: ground.Ground, sea: shapely.Geometry) -> ground.Ground:
    """The ground under the houses. The sea lies at 0."""
    grids = []
    for grid, half in ((surface.all, HALF), (surface.inner, INNER)):
        step = 2 * half / grid.shape[0]
        x, y = ground.centres(half, grid.shape[0])
        water = shapely.contains_xy(sea, x.ravel(), y.ravel()).reshape(x.shape)
        # Away from the shore, so that the sea does not pull the land down.
        land = np.where(water, np.nan, grid)
        hills = _smooth(land, WIDE / step / 2)
        over = np.where(water, 0, grid - hills)
        size = max(3, round(WIDE / step) // 2 * 2 + 1)
        # Every fourth cell is enough for a slowly changing share, and much faster.
        skip = max(1, size // 12)
        low = ndimage.percentile_filter(np.where(water, np.nan_to_num(over), over)[::skip, ::skip], LOW_SHARE, size=max(3, size // skip))
        low = ndimage.zoom(low, np.array(grid.shape) / np.array(low.shape), order=1)
        out = hills + np.minimum(_smooth(low, WIDE / step / 3), 0)
        grids.append(np.where(water, 0.0, np.maximum(np.nan_to_num(out), SHORE)))
    return ground.Ground(*grids)


def _smooth(grid: np.ndarray, sigma: float) -> np.ndarray:
    """A running mean that leaves out cells without a height."""
    known = ~np.isnan(grid)
    total = ndimage.gaussian_filter(np.where(known, grid, 0.0), sigma, mode="nearest")
    weight = ndimage.gaussian_filter(known.astype(float), sigma, mode="nearest")
    return np.where(weight > 1e-3, total / np.maximum(weight, 1e-3), 0.0)
