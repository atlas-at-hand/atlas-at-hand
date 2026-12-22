"""The bare ground around a city, estimated from a model of its surface.

Copernicus measured the tops of roofs and trees. In a dense city every cell is too high, by about half the height of its
houses. Streets and yards between them lie lower, so the ground is taken from the lowest cells around each place.
"""

from __future__ import annotations

import re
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
# The south-west corner in the name of a tile of one degree, as in Copernicus_DSM_COG_10_N39_00_E064_00_DEM.tif.
DEGREE = re.compile(r"_([NS])(\d\d)_00_([EW])(\d{3})_00_")


def rasters(data_dir: Path, source_id: str) -> Iterator[ground.Raster]:
    """One raster of the tiles around the city, as it can lie where four of them meet."""
    lon, lat = place.to_globe([-HALF, HALF], [-HALF, HALF])
    window = shapely.box(lon[0], lat[0], lon[1], lat[1]).buffer(city.MARGIN)
    tiles = [rasterio.open(raw_path(data_dir, file.sha256)) for file in city.lock(source_id).files if _near(file.name, window)]
    tiles = [tile for tile in tiles if shapely.box(*tile.bounds).intersects(window)]
    data, transform = merge(tiles)
    for tile in tiles:
        tile.close()
    yield ground.Raster(data[0].astype(float), transform, copernicus_dem.CRS, 30)


def _near(name: str, window: shapely.Polygon) -> bool:
    """Whether a tile can touch the window, by the degree in its name, so that a computer needs the tiles of its own cities
    only. A name without a degree may be anywhere."""
    found = DEGREE.search(name)
    if not found:
        return True
    south, west = int(found[2]) * (-1 if found[1] == "S" else 1), int(found[4]) * (-1 if found[3] == "W" else 1)
    return shapely.box(west, south, west + 1, south + 1).buffer(0.01).intersects(window)


def bare(surface: ground.Ground, sea: shapely.Geometry) -> ground.Ground:
    """The ground under the houses. The sea lies at 0."""
    grids = []
    for grid, half, middle in ((surface.all, HALF, (0.0, 0.0)), (surface.inner, INNER, surface.fine)):
        step = 2 * half / grid.shape[0]
        x, y = ground.centres(half, grid.shape[0], middle)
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
    return ground.Ground(*grids, surface.fine)


def _smooth(grid: np.ndarray, sigma: float) -> np.ndarray:
    """A running mean that leaves out cells without a height."""
    known = ~np.isnan(grid)
    total = ndimage.gaussian_filter(np.where(known, grid, 0.0), sigma, mode="nearest")
    weight = ndimage.gaussian_filter(known.astype(float), sigma, mode="nearest")
    return np.where(weight > 1e-3, total / np.maximum(weight, 1e-3), 0.0)
